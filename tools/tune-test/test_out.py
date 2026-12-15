import asyncio, json
from playwright.async_api import async_playwright
STATE = {"on": "j"}; sent = []
def audio():
    return {"ok": True, "volume": 60, "muted": False, "devices": [
        {"id": "h", "name": "TV (AMD High Definition Audio)", "kind": "hdmi", "on": STATE["on"] == "h"},
        {"id": "j", "name": "Speakers (Realtek Audio)", "kind": "jack", "on": STATE["on"] == "j"}],
        "eq": {"on": True, "cut": 80, "bass": -3, "voice": 0, "treble": 0, "tuned": True, "tv": "on", "trim": 3, "range": {}}}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        async def route(r):
            body = r.request.post_data_json if r.request.method == "POST" else None
            if body and body.get("action") == "pc_audio":
                sent.append(body)
                if body.get("device"): STATE["on"] = body["device"]
                resp = await r.fetch(method="POST", post_data=json.dumps({})) if False else None
                await r.fulfill(json={"audio": audio()})
            else: await r.continue_()
        await pg.route("**/api/karaoke*", route)
        await pg.goto("http://localhost:8099/"); await asyncio.sleep(2.5)
        await pg.evaluate("[...document.querySelectorAll('#tabs button')].find(b => b.dataset.mode === 'sing').click()"); await asyncio.sleep(3)
        print("shown:", not await pg.evaluate("document.querySelector('#outBox').hidden"), "|", await pg.inner_text("#outList"), "|", await pg.inner_text("#outMsg"))
        await pg.click('#outList button[data-id="h"]'); await asyncio.sleep(1)
        print("after tap HDMI:", STATE, "| on:", await pg.inner_text("#outList button.on"), "|", await pg.inner_text("#outMsg"))
        await pg.evaluate("document.querySelector('#outBox').scrollIntoView({block:'center'})"); await pg.screenshot(path="/tmp/tune/out.png")
        await pg.click('#outList button[data-id="j"]'); await asyncio.sleep(1); print("back to jack:", STATE, "sent:", sent[-1], "| tune sum:", await pg.inner_text("#tuneSum"))
        print("errors:", errs); await b.close()
asyncio.run(main())
