"""'Words were off' from Karaoke Go, end to end: the real players (home + travelling), the real app and page, the real
word finder's list (its video work stood in for). In Chrome at phone size."""
import json, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright
GO, APP, HOMEWF = "http://127.0.0.1:5555", "http://127.0.0.1:8101", "http://127.0.0.1:5656"
def get(u, body=None, t=15):
    req = urllib.request.Request(u, data=json.dumps(body).encode() if body is not None else None, headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=t) as r: return json.loads(r.read() or b"null")
res = []
def check(name, cond, show=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (("  -> " + str(show)[:170]) if show != "" else "")); sys.stdout.flush()
def wait(fn, secs=40, every=1.0):
    t0 = time.time()
    while time.time() - t0 < secs:
        try:
            v = fn()
            if v: return v
        except Exception: pass
        time.sleep(every)
    return None
for who, yt, title in (("Andrew", "ZBnineBall01", "Zach Bryan - Nine Ball (Official Music Video)"), ("Tristan", "MBT3amVideo1", "Matchbox Twenty - 3AM (Official Music Video)")):
    get(GO + "/api/add", {"who": who, "yt": yt, "title": title, "kind": "video", "channel": "x", "dur": 90})
now = wait(lambda: (get(GO + "/now_playing") or {}).get("now_playing"), 70)
check("Karaoke Go got the song from home and is playing it", now, now)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page(); errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("request", lambda r: reqs.append(r.url))
    ctx.request.post(APP + "/api/admin", data=json.dumps({"pin": "4321"}), headers={"content-type": "application/json"})
    pg.goto(APP + "/", wait_until="domcontentloaded")
    T = lambda sel: pg.evaluate("s => { const e = document.querySelector(s); return e ? e.innerText : null; }", sel)
    vis = lambda sel: pg.evaluate("s => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0; }", sel)
    g = wait(lambda: (T("#pkGrade") or "").strip(), 25)
    check("the playing song's report card shows on Karaoke Go's app", g, g.replace("\n", " ") if g else "")
    check("...asked through the app, never the word finder's port from the phone", any("/api/wf?words=" in u for u in reqs) and not any(":5556" in u for u in reqs))
    check("the list is hidden while nothing is reported", not vis("#rpBox"))
    pg.click("#pkOff"); pg.wait_for_timeout(1200)
    check("tapping Words were off says it is on the list", "On the list" in (T("#toast") or ""), T("#toast"))
    row = wait(lambda: vis("#rpBox") and T("#rpSum"), 10)
    check("the list appears on the app", row, row)
    pg.evaluate("() => { document.querySelector('#rpBox').open = true; }")
    home = get(HOMEWF + "/reports")
    check("home's word finder has the row, marked as from Karaoke Go", home["rows"] and home["rows"][0]["from"] == ["Karaoke Go"], (home["rows"] or [{}])[0].get("say"))
    say = lambda: (T("#rpBody") or "").replace("\n", " ")
    pg.evaluate("() => window.__rp = 1")
    s1 = wait(lambda: (pg.reload() or True) and False, 0)       # (no-op)
    def fresh():
        pg.evaluate("() => { const b = document.querySelector('#rpBox'); b.open = true; }")
        return say()
    t1 = wait(lambda: ("arcade PC does it" in json.dumps(get(APP + "/api/wf?reports=1"))) and get(APP + "/api/wf?reports=1")["rows"][0]["say"], 25)
    check("its words are redone, then its voice timing is the arcade PC's job", t1, t1)
    t2 = wait(lambda: get(APP + "/api/wf?reports=1")["rows"][0]["needs_you"] and get(APP + "/api/wf?reports=1")["rows"][0]["say"], 25)
    check("done: redone by the arcade PC, with how far the lines moved", t2 and "arcade PC (DESKTOP-0UQJ73T)" in t2 and "0.7 s" in t2, t2)
    pg.reload(wait_until="domcontentloaded"); wait(lambda: vis("#rpBox"), 15); pg.evaluate("() => { document.querySelector('#rpBox').open = true; }"); pg.wait_for_timeout(600)
    check("the app shows that row with Fixed / Still off", "Fixed" in say() and "Still off" in say() and "1 to check" in (T("#rpSum") or ""), T("#rpSum") + " | " + say()[:120])
    pg.click('#rpBody button[data-rp="off"]'); pg.wait_for_timeout(1500)
    check("Still off sends it round again the slow way", "slow and careful" in say(), say()[:140])
    pg.click('#rpBody button[data-rp="drop"]'); pg.wait_for_timeout(1500)
    check("✕ takes it off the list", get(HOMEWF + "/reports")["open"] == 0, T("#rpSum"))
    # --- no link home
    subprocess.run("/tmp/rig/stop_home.sh", shell=True)
    wait(lambda: not get(GO + "/api/info")["travel"]["ok"], 40)
    check("home is switched off: Karaoke Go notices", not get(GO + "/api/info")["travel"]["ok"])
    pg.click("#pkOff"); pg.wait_for_timeout(1500)
    check("with no link home the report is kept", "goes home as soon as home answers" in (T("#toast") or ""), T("#toast"))
    w = wait(lambda: "waiting to go home" in (T("#rpSum") or "") and T("#rpSum"), 20)
    check("...and the app says one is waiting to go home", w, w)
    subprocess.run("/tmp/rig/start_home.sh > /dev/null 2>&1", shell=True)
    sent = wait(lambda: get(HOMEWF + "/reports")["rows"] and [r for r in get(HOMEWF + "/reports")["rows"] if r["state"] != "closed"], 60)
    check("home comes back: the waiting report arrives by itself", sent, sent and sent[0]["title"])
    left = wait(lambda: get("http://127.0.0.1:5556/reports").get("waiting") == 0, 20)
    check("...and nothing is left waiting on Karaoke Go", left)
    check("no page errors", not errs, errs[:2])
    b.close()
print("%d of %d passed" % (sum(res), len(res)))
