"""What a page really shows: every element with an id that is on screen, the page's text, the requests it made and
its errors.   python3 truth.py URL OUT.json [seconds] [js to run first]"""
import json, sys
from playwright.sync_api import sync_playwright
url, out = sys.argv[1], sys.argv[2]
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 10
pre = sys.argv[4] if len(sys.argv) > 4 else ""
LOOK = """() => { const vis = e => { if (!e.getClientRects().length) return false; const s = getComputedStyle(e); return s.visibility !== "hidden" && s.display !== "none"; };
  const ids = {}; document.querySelectorAll("[id]").forEach(e => { ids[e.id] = vis(e); });
  const btn = [...document.querySelectorAll("button, a, summary, input, select")].filter(vis).map(e => (e.id ? "#" + e.id + " " : "") + (e.innerText || e.value || e.placeholder || "").trim().replace(/\\s+/g, " ").slice(0, 40));
  return {ids, buttons: btn, text: document.body.innerText.replace(/[ \\t]+/g, " ").replace(/\\n\\s*\\n+/g, "\\n").trim(), cls: document.body.className}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 390, "height": 844})
    errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.on("console", lambda m: errs.append("console: " + m.text[:200]) if m.type == "error" else None)
    pg.on("requestfinished", lambda r: reqs.append(r.method + " " + r.url.split("//", 1)[1].split("/", 1)[1].split("?")[0] if "//" in r.url else r.url[:40]))
    pg.on("requestfailed", lambda r: reqs.append("FAILED " + r.method + " " + r.url[:90]))
    pg.goto(url, wait_until="domcontentloaded")
    if pre:
        pg.wait_for_timeout(1500); pg.evaluate(pre)
    pg.wait_for_timeout(int(secs * 1000))
    d = pg.evaluate(LOOK); d["errors"] = errs
    cnt = {}
    for r in reqs: cnt[r] = cnt.get(r, 0) + 1
    d["requests"] = cnt
    json.dump(d, open(out, "w"), indent=1, ensure_ascii=False)
    vis = sorted(k for k, v in d["ids"].items() if v)
    print(len(d["ids"]), "ids,", len(vis), "on screen;", len(errs), "errors;", "body class:", d["cls"])
    b.close()
