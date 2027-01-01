"""The guests' page, the parts a guest reaches through "Need an idea?": tap a song on an idea tab and it goes in the
player's line, take it back out with Remove, Surprise me, and a tab name saved by an older page.
    python3 guest_ideas.py APP PLAYER        e.g. http://127.0.0.1:8101 http://127.0.0.1:5555
Needs a rig's player running (run_homeonly.sh). It adds one song to the line and takes it out again."""
import json, sys, urllib.request
from playwright.sync_api import sync_playwright
app, player = sys.argv[1].rstrip("/"), sys.argv[2].rstrip("/")
if not any(h in player for h in ("127.0.0.1", "localhost")):
    sys.exit("this adds and removes songs: only for a pretend player on this computer")
q = lambda: json.loads(urllib.request.urlopen(player + "/get_queue", timeout=5).read())
mine = lambda: [x for x in q() if x.get("user") == "Idea Ida"]
res = []
def check(ok, what, got=""):
    res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + what + (("  -> " + str(got)[:150]) if got != "" else ""))
SAVED = "try { localStorage.setItem('trivia_name', 'Idea Ida'); localStorage.setItem('play_view', 'sing'); localStorage.setItem('idea_tab', '%s'); } catch (e) {}"
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    def page(tab):
        ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.add_init_script(SAVED % tab)
        pg = ctx.new_page(); pg.errs, pg.posts = [], []
        pg.on("pageerror", lambda e: pg.errs.append(str(e)[:200]))
        pg.on("request", lambda r: pg.posts.append(r.post_data or "") if r.method == "POST" and "/api/songs" in r.url else None)
        pg.goto(app + "/play", wait_until="domcontentloaded"); pg.wait_for_timeout(3000)
        return pg
    on = lambda pg: pg.evaluate("() => (document.querySelector('#sgTabs button.on') || {dataset: {}}).dataset.k || ''")
    rows = lambda pg: pg.evaluate("() => [...document.querySelectorAll('#sgIdeas .idea b')].map(e => e.textContent)")

    # a tab name an older page saved (the jukebox's lists are gone): the page opens on the first tab, no error
    pg = page("g_rock")
    check(on(pg) == "home" and not pg.errs, "a tab name saved by an older page opens the first tab, no error", (on(pg), pg.errs))
    tabs = pg.evaluate("() => [...document.querySelectorAll('#sgTabs button')].map(e => e.dataset.k)")
    check(tabs == ["home", "top", "taylor", "faves", "tonight", "country", "duets", "room", "xmas", "decades", "easy", "random"], "the twelve karaoke idea tabs, in order", tabs)
    check(pg.inner_text("#sgPickCat").strip().lower() == "pick how, then your song", "the card is headed Pick how, then your song", pg.inner_text("#sgPickCat"))
    errs = list(pg.errs); pg.context.close()

    # tap a song on an idea tab: the page finds its version and it is in the player's line
    pg = page("taylor")
    check(on(pg) == "taylor" and "Love Story" in rows(pg), "the Taylor Swift tab lists its songs", rows(pg)[:3])
    n0 = len(q())
    pg.evaluate("() => [...document.querySelectorAll('#sgIdeas .idea')].find(r => r.querySelector('b').textContent === 'Love Story').querySelector('button').click()")
    for _ in range(40):
        pg.wait_for_timeout(500)
        if mine(): break
    m = mine()
    check(len(m) == 1 and "love story" in (m[0].get("title") or "").lower(), "tapping Sing on an idea puts that song in the player's line", [(x.get("user"), x.get("title")) for x in m])
    check(len(q()) == n0 + 1, "the line grew by exactly one", "%d -> %d" % (n0, len(q())))
    pg.wait_for_timeout(2500)
    btn = pg.evaluate("() => { const r = [...document.querySelectorAll('#sgIdeas .idea')].find(r => r.querySelector('b').textContent === 'Love Story'); return r ? r.querySelector('button').textContent : ''; }")
    check(btn in ("✓ Added", "In line"), "its button says it is added", btn)
    check("Remove" in pg.inner_text("#sgLine"), "Up next shows it with Remove", pg.inner_text("#sgLine").replace("\n", " | ")[:120])

    # take it back out
    pg.evaluate("() => document.querySelector('#sgLine button.unpick').click()")
    for _ in range(20):
        pg.wait_for_timeout(500)
        if not mine(): break
    check(not mine() and len(q()) == n0, "Remove takes it back out of the player's line", "%d in line" % len(q()))
    check("Removed" in pg.inner_text("#sgMsg"), "the page says it was removed", pg.inner_text("#sgMsg")[:80])

    # Surprise me: five songs, a new five on the next tap
    pg.evaluate("() => document.querySelector('#sgTabs button[data-k=\"random\"]').click()"); pg.wait_for_timeout(600)
    a = rows(pg)
    pg.evaluate("() => document.querySelector('#sgTabs button[data-k=\"random\"]').click()"); pg.wait_for_timeout(600)
    c = rows(pg)
    check(len(a) == 5 and len(c) == 5 and a != c, "Surprise me gives five songs, and another five on the next tap", (a[:2], c[:2]))
    sent = [json.loads(x).get("action") or "add" for x in pg.posts if x]
    check(sent == ["add", "unpick"], "the page sent one add and one take-back, nothing else", sent)
    check(not pg.errs and not errs, "no page errors", pg.errs + errs)
    b.close()
print("%d of %d passed" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
