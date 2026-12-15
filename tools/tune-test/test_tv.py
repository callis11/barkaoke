import asyncio, json, sys, time, urllib.request
from playwright.async_api import async_playwright
BASE = "http://localhost:5611"
def post(path, body):
    r = urllib.request.Request(BASE + path, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=10).read() or b"{}")
def get(path):
    return json.loads(urllib.request.urlopen(BASE + path, timeout=10).read())

MEASURE = """
async () => {
  const c = TUNE.ctx; if (!c || !TUNE.src) return {state: TUNE.state, hooked: false, ctx: c ? c.state : null};
  const mk = () => { const a = c.createAnalyser(); a.fftSize = 32768; a.smoothingTimeConstant = 0; return a; };
  const pre = mk(), post = mk();
  TUNE.src.connect(pre); TUNE.n.out.connect(post);
  await new Promise(r => setTimeout(r, 1500));
  const read = a => { const b = new Float32Array(a.frequencyBinCount); a.getFloatFrequencyData(b); return b; };
  const A = read(pre), B = read(post), hz = c.sampleRate / 32768;
  const at = (arr, f) => { const i = Math.round(f / hz); let m = -999; for (let k = i - 3; k <= i + 3; k++) m = Math.max(m, arr[k]); return m; };
  const out = {};
  for (const f of [50, 150, 1000, 8000]) out[f] = {pre: +at(A, f).toFixed(1), post: +at(B, f).toFixed(1), diff: +(at(B, f) - at(A, f)).toFixed(1)};
  // what the browser itself says the filters do (its own maths, not ours)
  const fr = new Float32Array([30, 40, 50, 60, 80, 100, 125, 150, 200, 300, 500, 1000, 2500, 6000, 10000]);
  const tot = new Float32Array(fr.length).fill(0);
  const used = TUNE.key.split("|")[1] > 0 ? ["hp1", "hp2", "bass", "voice", "treble"] : ["bass", "voice", "treble"];
  for (const k of used) { const m = new Float32Array(fr.length), p = new Float32Array(fr.length); TUNE.n[k].getFrequencyResponse(fr, m, p);
    for (let i = 0; i < fr.length; i++) tot[i] += 20 * Math.log10(m[i]); }
  const resp = {}; fr.forEach((f, i) => resp[f] = +tot[i].toFixed(2));
  try { TUNE.src.disconnect(pre); TUNE.n.out.disconnect(post); } catch (e) {}
  return {state: TUNE.state, hooked: true, ctx: c.state, key: TUNE.key, rate: c.sampleRate, outGain: +TUNE.n.out.gain.value.toFixed(4), lat: [c.baseLatency, c.outputLatency], tones: out, resp,
          video: {paused: v.paused, t: +v.currentTime.toFixed(1), vol: v.volume}};
}
"""
async def main(flag=True):
    async with async_playwright() as p:
        args = ["--no-sandbox"] + (["--autoplay-policy=no-user-gesture-required"] if flag else [])
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=args)
        pg = await b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        await pg.goto(BASE + "/tv")
        await asyncio.sleep(1.5)
        print("idle:", await pg.evaluate("({state: TUNE.state, ctx: TUNE.ctx && TUNE.ctx.state, hooked: !!TUNE.src})"))
        post("/api/add", {"who": "Test", "yt": "tunetest001", "title": "Test Tones (Karaoke Version)", "kind": "karaoke"})
        for _ in range(40):
            await asyncio.sleep(0.5)
            st = await pg.evaluate("({paused: v.paused, t: v.currentTime, src: v.src})")
            if not st["paused"] and st["t"] > 1.0: break
        print("playing:", st)
        if not flag:
            print("no-flag:", await pg.evaluate("({state: TUNE.state, ctx: TUNE.ctx && TUNE.ctx.state, hooked: !!TUNE.src})"), "| PC sees:", get("/api/audio")["eq"]["tv"])
            await b.close(); print("errors:", errs); return
        r = await pg.evaluate(MEASURE); print("TUNED (bar):", json.dumps(r)); print("PC sees:", get("/api/audio")["eq"]["tv"])
        # change live: more cut, bass up (boost -> turned down to match)
        post("/api/audio", {"eq": {"cut": 120, "bass": 4, "treble": -6}}); await asyncio.sleep(1.2)
        r = await pg.evaluate(MEASURE); print("cut120 bass+4 treble-6:", json.dumps(r))
        post("/api/audio", {"eq": {"cut": 0, "bass": 0, "treble": 0, "voice": 0}}); await asyncio.sleep(1.2)
        r = await pg.evaluate(MEASURE); print("on, everything at 0:", json.dumps(r))
        post("/api/audio", {"eq": {"on": False}}); await asyncio.sleep(1.2)
        r = await pg.evaluate("""async () => { const c = TUNE.ctx, a = c.createAnalyser(); a.fftSize = 32768; TUNE.src.connect(a); const d = c.createAnalyser(); 
            await new Promise(r => setTimeout(r, 1200)); const b = new Float32Array(a.frequencyBinCount); a.getFloatFrequencyData(b);
            return {state: TUNE.state, key: TUNE.key, playing: !v.paused, t: +v.currentTime.toFixed(1), src50: +Math.max(...b.slice(30, 40)).toFixed(1)}; }""")
        print("switched OFF mid-song:", r, "| PC sees:", get("/api/audio")["eq"]["tv"])
        post("/api/audio", {"eq": {"reset": True}}); await asyncio.sleep(1.2)
        r = await pg.evaluate(MEASURE); print("reset -> bar again:", json.dumps({k: r[k] for k in ("state", "key", "outGain", "tones")}))
        t0 = await pg.evaluate("v.currentTime"); await asyncio.sleep(3); t1 = await pg.evaluate("v.currentTime")
        print("video keeps time: %.2f s of song in 3.00 s" % (t1 - t0))
        # off + song over -> page goes back to plain
        post("/api/audio", {"eq": {"on": False}}); post("/skip", {}); await asyncio.sleep(4)
        print("after off + skip:", await pg.evaluate("({state: TUNE.state, hooked: !!TUNE.src, ctx: TUNE.ctx && TUNE.ctx.state})"), "| PC sees:", get("/api/audio")["eq"]["tv"])
        post("/api/audio", {"eq": {"reset": True}})
        await b.close()
        print("errors:", errs)
asyncio.run(main(flag=(len(sys.argv) < 2)))
