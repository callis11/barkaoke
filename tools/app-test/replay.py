"""Does the page still SEND the same things? Two copies of the app page (before and after a clean-up) are each opened
in Chrome and every control on them is pressed, in the same order. Neither talks to a real server while this runs:
every /api/ call is answered from the same recorded answers, so both pages see exactly the same world, and whatever
they send is written down and compared.

    python3 replay.py record SERVER FIXTURES.json          # ask a real, running app for a set of answers, once
    python3 replay.py run URL FIXTURES.json OUT.json [PIN] [JS]   # press everything on one page; what it sent -> OUT.json
    python3 replay.py cmp A.json B.json                    # compare two runs
"""
import json, sys, urllib.parse, urllib.request

SKIP = ["#admLock", "#goUpd", "#pinSave"]          # lock and leave / update the PC / change the PIN: not pressed


def api(base, path, body=None):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"null")


def record(base, out):
    fx = {}
    view = api(base, "/api/karaoke"); fx["GET /api/karaoke"] = view
    now = ((view.get("pikaraoke") or {}).get("now") or {}).get("title") or "x"
    for p in ("/api/game", "/api/admin", "/api/songs", "/api/songs?q=taylor", "/api/wf?reports=1", "/api/wf?words=" + urllib.parse.quote(now),
              "/api/songs?kind=video&q=taylor", "/api/songs?ready=1", "/api/songs?genre=country", "/api/game?pid=x"):          # (the last four: the guests' page)
        fx["GET " + p.split("=")[0] + ("=" if "=" in p else "")] = api(base, p)
    for name, body in (("vol", {"action": "vol", "what": "karaoke", "step": 0}), ("pc_audio", {"action": "pc_audio"}), ("pc_corner", {"action": "pc_corner"}),
                       ("pc_info", {"action": "pc_info"}), ("pc_wifi", {"action": "pc_wifi"}), ("om", {"action": "om"}),
                       ("mode jukebox", {"action": "mode", "mode": "jukebox"}), ("mode off", {"action": "mode", "mode": "off"}), ("mode pikaraoke", {"action": "mode", "mode": "pikaraoke"})):
        fx["POST /api/karaoke " + name] = api(base, "/api/karaoke", body)
    for a in ("open", "start", "end"):
        fx["POST /api/game " + a] = api(base, "/api/game", {"action": a})
    json.dump(fx, open(out, "w"), indent=1, ensure_ascii=False)
    print("recorded", len(fx), "answers; playing:", now)


def run(url, fxfile, out, pin="", init=""):
    from playwright.sync_api import sync_playwright
    fx = json.load(open(fxfile))
    base = url.split("//")[0] + "//" + url.split("//")[1].split("/")[0]
    state = {"view": fx["GET /api/karaoke"], "game": fx["GET /api/game"]}
    sent, gets, errs = [], set(), []

    def handle(route, req):
        u = urllib.parse.urlparse(req.url)
        if req.method == "GET":
            gets.add(u.path + ("?" + u.query.split("=")[0] if u.query else ""))
            key = "GET " + u.path + ("?" + u.query.split("=")[0] + "=" if u.query else "")
            ans = state["view"] if u.path == "/api/karaoke" else state["game"] if u.path == "/api/game" and not u.query else fx.get(key, fx.get("GET " + u.path, {}))
        else:
            try: body = json.loads(req.post_data or "null")
            except ValueError: body = req.post_data
            sent.append([u.path, body])
            a = (body or {}).get("action") if isinstance(body, dict) else None
            if u.path == "/api/karaoke":
                ans = fx.get("POST /api/karaoke " + (a + " " + str(body.get("mode")) if a == "mode" else str(a)))
                if ans is None: ans = state["view"]
                if isinstance(ans, dict) and "spotify" in ans: state["view"] = ans
            elif u.path == "/api/game":
                ans = fx.get("POST /api/game " + str(a), state["game"]); state["game"] = ans
            else:
                ans = {"ok": True}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(ans))

    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        if pin: ctx.request.post(base + "/api/admin", data=json.dumps({"pin": pin}), headers={"content-type": "application/json"})
        if init: ctx.add_init_script(init)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("dialog", lambda d: d.accept())
        pg.route("**/api/**", handle)
        pg.goto(url, wait_until="domcontentloaded"); pg.wait_for_timeout(5000)
        pressed = []
        for rnd in (1, 2, 3):                  # three times: each round also presses what the one before opened
            if rnd == 2:
                for box in ("#pkQ", "#sgQ"):
                    if pg.query_selector(box) and pg.is_visible(box): pg.fill(box, "taylor")
            els = pg.query_selector_all("summary, button, input[type=checkbox], input[type=range]")
            for el in els:
                try:
                    tag = el.evaluate("e => (e.id ? '#' + e.id : e.tagName.toLowerCase() + ':' + (e.innerText || e.value || '').trim().replace(/\\s+/g, ' ').slice(0, 24))")
                    if tag in SKIP or not el.is_visible(): continue
                    if el.evaluate("e => e.type === 'range'"):
                        el.evaluate("e => { e.value = 37; e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }")
                    else:
                        el.click(timeout=1500)
                    pressed.append(tag); pg.wait_for_timeout(450)
                except Exception as x:
                    pressed.append("(couldn't press) " + str(x).split("\n")[0][:40])
            pg.wait_for_timeout(1500)
        text = pg.evaluate("() => document.body.innerText.replace(/[ \\t]+/g, ' ').replace(/\\n\\s*\\n+/g, '\\n').trim()")
        json.dump({"sent": sent, "gets": sorted(gets), "pressed": pressed, "errors": errs, "text": text}, open(out, "w"), indent=1, ensure_ascii=False)
        print(out, "| pressed:", len(pressed), "| sent:", len(sent), "| kinds of reads:", len(gets), "| page errors:", len(errs), "| url now:", pg.url.replace(base, ""))
        b.close()


def cmp(a, b):
    import difflib
    A, B = json.load(open(a)), json.load(open(b))
    sa, sb = [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in A["sent"]], [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in B["sent"]]
    d = [l for l in difflib.unified_diff(sa, sb, "before", "after", lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
    print("pressed: %d / %d, the same controls in the same order: %s" % (len(A["pressed"]), len(B["pressed"]), A["pressed"] == B["pressed"]))
    if A["pressed"] != B["pressed"]:
        [print("   ", l[:120]) for l in difflib.unified_diff(A["pressed"], B["pressed"], lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))][:20]
    print("sent to the server: %d / %d; lines that differ: %d" % (len(sa), len(sb), len(d)))
    for l in d[:30]: print("   ", l[:230])
    print("kinds of reads only before:", sorted(set(A["gets"]) - set(B["gets"])), "| only after:", sorted(set(B["gets"]) - set(A["gets"])))
    t = [l for l in difflib.unified_diff(A["text"].split("\n"), B["text"].split("\n"), lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
    print("page text at the end, lines that differ:", len(t)); [print("   ", l[:200]) for l in t[:14]]
    print("page errors before:", A["errors"][:3], "| after:", B["errors"][:3])


if __name__ == "__main__":
    {"record": record, "run": run, "cmp": cmp}[sys.argv[1]](*sys.argv[2:])
