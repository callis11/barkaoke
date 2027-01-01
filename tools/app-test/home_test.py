"""'Words were off' on the home karaoke PC's own app, end to end: the real player, the real app and page (started by the
player itself), the real word finder's list (its video work stood in for). In Chrome at phone size."""
import json, sys, time, urllib.request
from playwright.sync_api import sync_playwright
PC, APP, WF = "http://127.0.0.1:5555", "http://127.0.0.1:8101", "http://127.0.0.1:5556"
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
    get(PC + "/api/add", {"who": who, "yt": yt, "title": title, "kind": "video", "channel": "x", "dur": 90})
now = wait(lambda: (get(PC + "/now_playing") or {}).get("now_playing"), 90)
check("the home PC is playing the song", now, now)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page(); errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("request", lambda r: reqs.append(r.url))
    adm = get(APP + "/api/admin")
    check("at home there is no PIN, as before", adm.get("gate") is False and adm.get("place") == "Basement", adm)
    ctx.request.post(APP + "/api/admin", data=json.dumps({"pin": "4321"}), headers={"content-type": "application/json"})
    pg.goto(APP + "/", wait_until="domcontentloaded")
    T = lambda sel: pg.evaluate("s => { const e = document.querySelector(s); return e ? e.innerText : null; }", sel)
    vis = lambda sel: pg.evaluate("s => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0; }", sel)
    check("the page is the home one (not a traveller)", "traveller" not in (pg.evaluate("() => document.body.className") or ""), pg.evaluate("() => document.body.className + ' | ' + document.title"))
    g = wait(lambda: (T("#pkGrade") or "").strip(), 25)
    check("the playing song's report card shows", g, g.replace("\n", " ") if g else "")
    check("...asked through the app, never the word finder's port from the phone", any("/api/wf?words=" in u for u in reqs) and not any(":5556" in u for u in reqs))
    check("the list is hidden while nothing is reported", not vis("#rpBox"))
    pg.click("#pkOff"); pg.wait_for_timeout(1200)
    check("tapping Words were off says it is on the list", "On the list" in (T("#toast") or ""), T("#toast"))
    row = wait(lambda: vis("#rpBox") and T("#rpSum"), 10)
    check("the list appears on the app", row, row)
    rows = get(WF + "/reports")
    check("the word finder has the row, marked as from the basement", rows["rows"] and rows["rows"][0]["from"] == ["Basement"], (rows["rows"] or [{}])[0].get("from"))
    say = lambda: (T("#rpBody") or "").replace("\n", " ")
    t1 = wait(lambda: ("arcade PC does it" in json.dumps(get(APP + "/api/wf?reports=1"))) and get(APP + "/api/wf?reports=1")["rows"][0]["say"], 25)
    check("its words are redone, then its voice timing is the arcade PC's job", t1, t1)
    t2 = wait(lambda: get(APP + "/api/wf?reports=1")["rows"][0]["needs_you"] and get(APP + "/api/wf?reports=1")["rows"][0]["say"], 25)
    check("done: redone by the arcade PC, with how far the lines moved", t2 and "arcade PC (DESKTOP-0UQJ73T)" in t2, t2)
    pg.reload(wait_until="domcontentloaded"); wait(lambda: vis("#rpBox"), 15); pg.evaluate("() => { document.querySelector('#rpBox').open = true; }"); pg.wait_for_timeout(600)
    check("the app shows that row with Fixed / Still off", "Fixed" in say() and "Still off" in say() and "1 to check" in (T("#rpSum") or ""), (T("#rpSum") or "") + " | " + say()[:120])
    pg.screenshot(path="/tmp/cut/home-list.png")
    pg.click('#rpBody button[data-rp="ok"]'); pg.wait_for_timeout(1500)
    check("Fixed closes it", get(WF + "/reports")["open"] == 0, T("#rpSum"))
    check("no page errors", not errs, errs[:2])
    b.close()
print("%d of %d passed" % (sum(res), len(res)))
