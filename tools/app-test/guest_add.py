"""A guest adds a song through the guests' page, for real: name, search, tap the song, and it is in the player's line."""
import json, sys, urllib.request
from playwright.sync_api import sync_playwright
app, player = sys.argv[1], sys.argv[2]
q = lambda: json.loads(urllib.request.urlopen(player + "/get_queue", timeout=5).read())
before = len(q())
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    pg = b.new_context(viewport={"width": 390, "height": 844}).new_page(); errs, posts = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("request", lambda r: posts.append(r.post_data) if r.method == "POST" and "/api/songs" in r.url else None)
    pg.on("dialog", lambda d: d.accept())
    pg.goto(app + "/play", wait_until="domcontentloaded"); pg.wait_for_timeout(2500)
    print("lands on:", pg.evaluate("() => document.querySelector('#ttl').textContent"))
    pg.evaluate("""() => document.querySelector('#sw button[data-v="sing"]').click()"""); pg.wait_for_timeout(800)      # (the ticker's page opens on Trivia)
    print("asks for a name:", pg.is_visible("#sgNm"))
    pg.fill("#sgNm", "Guest Gus"); pg.click("#sgSave"); pg.wait_for_timeout(1500)
    pg.fill("#sgQ", "taylor swift love story"); pg.click("#sgFind"); pg.wait_for_timeout(5000)
    res = pg.query_selector_all("#sgRes button")
    print("results:", len(res), "| first:", (res[0].inner_text() if res else "").replace("\n", " ")[:70])
    if res: res[0].click(); pg.wait_for_timeout(1200)
    armed = pg.query_selector("#sgRes button[data-armed='1'], #sgRes button.armed")
    if armed: armed.click()
    pg.wait_for_timeout(4000)
    print("the page said:", (pg.inner_text("#sgMsg") or "").replace("\n", " ")[:130])
    print("sent:", [x[:120] for x in posts])
    line = q()
    print("player's line: %d -> %d | last: %s" % (before, len(line), (line[-1].get("user"), line[-1].get("title")) if line else None))
    print("up next on the page:", pg.inner_text("#sgLine").replace("\n", " | ")[:200])
    print("page errors:", errs)
    b.close()
