"""Karaoke Go's admin page in a real browser: give the PIN on the guests' page, then record what the app shows.
   python3 go_truth.py BASE OUT.json PIN"""
import json, sys
from playwright.sync_api import sync_playwright
base, out, pin = sys.argv[1], sys.argv[2], sys.argv[3]
LOOK = open("/tmp/cut/truth.py").read().split('LOOK = """')[1].split('"""')[0]
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page(); errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.on("requestfinished", lambda r: reqs.append(r.method + " /" + r.url.split("//", 1)[1].split("/", 1)[1].split("?")[0]))
    r = pg.goto(base + "/", wait_until="domcontentloaded"); pg.wait_for_timeout(2500)
    first = {"landed_on": pg.url.replace(base, ""), "text": pg.evaluate("() => document.body.innerText.slice(0, 300)")}
    resp = ctx.request.post(base + "/api/admin", data=json.dumps({"pin": pin}), headers={"content-type": "application/json"})
    first["pin_answer"] = resp.status
    pg.goto(base + "/", wait_until="domcontentloaded"); pg.wait_for_timeout(9000)
    d = pg.evaluate(LOOK); d["errors"] = errs; d["first"] = first; d["title"] = pg.title()
    cnt = {}
    for x in reqs: cnt[x] = cnt.get(x, 0) + 1
    d["requests"] = cnt
    json.dump(d, open(out, "w"), indent=1, ensure_ascii=False)
    print("landed first on:", first["landed_on"], "| PIN answer:", first["pin_answer"], "| title:", d["title"], "| on screen:", sum(d["ids"].values()), "| errors:", len(errs), "| class:", d["cls"])
    b.close()
