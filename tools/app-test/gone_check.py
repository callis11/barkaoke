"""Did the style clean-up remove a rule that was doing something? Every removed selector is tried on the page as it
was BEFORE the clean-up, in a real browser: none may match an element.
   python3 gone_check.py URL GONE.txt [PIN] [js to run first]"""
import json, re, sys
from playwright.sync_api import sync_playwright
url, gone = sys.argv[1], sys.argv[2]
pin = sys.argv[3] if len(sys.argv) > 3 else ""
steps = sys.argv[4:]          # each: "javascript@@seconds to wait after it"
base = url.split("//")[0] + "//" + url.split("//")[1].split("/")[0]
sels = []
for l in open(gone, encoding="utf-8"):
    l = l.strip().replace("(one of several) ", "")
    if not l or l.startswith("@"): continue
    for part in re.split(r",(?![^(]*\))", l):
        base_sel = re.sub(r"::[\w-]+(\([^)]*\))?", "", part.strip())
        base_sel = re.sub(r":(hover|active|focus|focus-visible|disabled|checked|visited|placeholder-shown|first-child|last-child)\b", "", base_sel).strip()
        if base_sel: sels.append((part.strip(), base_sel))
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    if pin: ctx.request.post(base + "/api/admin", data=json.dumps({"pin": pin}), headers={"content-type": "application/json"})
    pg.goto(url, wait_until="domcontentloaded"); pg.wait_for_timeout(7000)
    pg.on("dialog", lambda d: d.accept())
    CHECK = """sels => sels.map(([full, s]) => { try { const e = document.querySelector(s); return e ? [full, e.tagName + (e.id ? "#" + e.id : "") + "." + e.className] : null; } catch (x) { return null; } }).filter(Boolean)"""
    seen = {}
    for i, st in enumerate([""] + steps):
        js, _, w = st.partition("@@")
        if js: pg.evaluate(js)
        pg.wait_for_timeout(int(float(w or 1) * 1000))
        pg.evaluate("() => document.querySelectorAll('details').forEach(d => { d.open = true; })"); pg.wait_for_timeout(1500)
        for full, what in pg.evaluate(CHECK, sels): seen.setdefault(full, (i, what))
        print("  after step %d: %s | game: %s" % (i, (js or "page loaded")[:60], pg.evaluate("() => (document.querySelector('#gameStatus') || {}).innerText || ''")[:60].replace("\n", " ")))
    print(url, "| class:", pg.evaluate("() => document.body.className"), "| removed selectors tried:", len(sels), "| matched something at some point:", len(seen))
    for k, (i, what) in list(seen.items())[:30]: print("   step", i, k[:90], "->", what[:60])
    b.close()
