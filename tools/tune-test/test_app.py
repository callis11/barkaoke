import asyncio, json, urllib.request
from playwright.async_api import async_playwright
PC = "http://localhost:5611"
def eq(): return json.loads(urllib.request.urlopen(PC + "/api/audio", timeout=10).read())["eq"]
def post(body):
    r = urllib.request.Request(PC + "/api/audio", json.dumps(body).encode(), {"content-type": "application/json"}); urllib.request.urlopen(r, timeout=10).read()
async def main():
    post({"eq": {"reset": True}})
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://localhost:8099/"); await asyncio.sleep(2.5)
        tabs = await pg.evaluate("[...document.querySelectorAll('#tabs button')].map(b => b.dataset.mode + ':' + b.textContent.trim())"); print("tabs:", tabs)
        await pg.evaluate("(() => { const b = [...document.querySelectorAll('#tabs button')].find(b => /music|karaoke/i.test(b.dataset.mode + b.textContent)); if (b) b.click(); })()")
        await asyncio.sleep(3)
        vis = await pg.evaluate("(() => { const e = document.querySelector('#tuneBox'); const r = e.getBoundingClientRect(); return {hidden: e.hidden, h: r.height, sum: document.querySelector('#tuneSum').textContent, simple: document.body.className}; })()")
        print("card:", vis)
        await pg.evaluate("document.querySelector('#tuneBox').scrollIntoView({block: 'center'})"); await pg.screenshot(path="/tmp/tune/app_closed.png")
        await pg.click("#tuneBox > summary"); await asyncio.sleep(0.5)
        await pg.evaluate("document.querySelector('#tuneBox').scrollIntoView({block: 'start'})"); await pg.screenshot(path="/tmp/tune/app_open.png")
        print("msg:", await pg.inner_text("#tuneMsg"))
        # bass down twice (one send after the taps stop)
        await pg.click('.tuneRow[data-k="bass"] .tuneB[data-d="-1"]'); await pg.click('.tuneRow[data-k="bass"] .tuneB[data-d="-1"]'); await asyncio.sleep(1.2)
        print("after bass - -:", {k: eq()[k] for k in ("on", "cut", "bass", "voice", "treble", "tuned")}, "| shown:", await pg.inner_text("#tuneBass"), "| reset shown:", not await pg.evaluate("document.querySelector('#tuneReset').hidden"))
        await pg.click('.tuneRow[data-k="voice"] .tuneB[data-d="1"]'); await asyncio.sleep(1.0)
        await pg.click('#tuneCut button[data-c="100"]'); await asyncio.sleep(1.0)
        e = eq(); print("after voice + and cut 100:", {k: e[k] for k in ("on", "cut", "bass", "voice", "treble", "tuned", "trim")}, "| sum:", await pg.inner_text("#tuneSum"))
        await pg.evaluate("document.querySelector('#tuneBox').scrollIntoView({block: 'start'})"); await pg.screenshot(path="/tmp/tune/app_changed.png")
        await pg.click('#tuneSw button[data-on="0"]'); await asyncio.sleep(1.0)
        print("off:", eq()["on"], "| sum:", await pg.inner_text("#tuneSum"), "| msg:", await pg.inner_text("#tuneMsg"))
        await pg.click('#tuneSw button[data-on="1"]'); await asyncio.sleep(0.8)
        await pg.click('#tuneReset'); await asyncio.sleep(1.0)
        e = eq(); print("reset:", {k: e[k] for k in ("on", "cut", "bass", "voice", "treble", "tuned")}, "| sum:", await pg.inner_text("#tuneSum"))
        # limits: hammer bass + 30 times
        for _ in range(30): await pg.click('.tuneRow[data-k="bass"] .tuneB[data-d="1"]')
        await asyncio.sleep(1.0); print("bass after 30 x +:", eq()["bass"], "trim:", eq()["trim"])
        await pg.click('#tuneReset'); await asyncio.sleep(0.8)
        print("page errors:", errs)
        await b.close()
asyncio.run(main())
