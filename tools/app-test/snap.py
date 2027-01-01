"""What a page shows, with where: every element with an id (on screen? its box), the text, the buttons, errors.
   python3 snap.py URL OUT.json [PIN]      (with a PIN: it is given first, as on a travelling player)"""
import json, sys
from playwright.sync_api import sync_playwright
url, out = sys.argv[1], sys.argv[2]
pin = sys.argv[3] if len(sys.argv) > 3 else ""
init = sys.argv[4] if len(sys.argv) > 4 else ""      # javascript to run before the page's own (to set a saved name, say)
base = url.split("//")[0] + "//" + url.split("//")[1].split("/")[0]
LOOK = """() => { const vis = e => { if (!e.getClientRects().length) return false; const s = getComputedStyle(e); return s.visibility !== "hidden" && s.display !== "none"; };
  document.querySelectorAll("details").forEach(d => { d.open = true; });
  const ids = {}, box = {}; document.querySelectorAll("[id]").forEach(e => { ids[e.id] = vis(e); if (ids[e.id]) { const r = e.getBoundingClientRect(); box[e.id] = [Math.round(r.left), Math.round(r.top + scrollY), Math.round(r.width), Math.round(r.height)]; } });
  const all = [...document.querySelectorAll("body *")].filter(vis).map(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return e.tagName + (e.id ? "#" + e.id : "") + " " + Math.round(r.left) + "," + Math.round(r.top + scrollY) + " " + Math.round(r.width) + "x" + Math.round(r.height) + " " + s.color + " " + s.backgroundColor + " " + s.fontSize + " " + s.fontWeight + " " + s.borderTopColor; });
  const btn = [...document.querySelectorAll("button, a, summary, input, select")].filter(vis).map(e => (e.id ? "#" + e.id + " " : "") + (e.innerText || e.value || e.placeholder || "").trim().replace(/\\s+/g, " ").slice(0, 40));
  return {ids, box, all, buttons: btn, text: document.body.innerText.replace(/[ \\t]+/g, " ").replace(/\\n\\s*\\n+/g, "\\n").trim(), cls: document.body.className, title: document.title}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.on("console", lambda m: errs.append("console: " + m.text[:200]) if m.type == "error" else None)
    if pin:
        ctx.request.post(base + "/api/admin", data=json.dumps({"pin": pin}), headers={"content-type": "application/json"})
    pg.goto(url, wait_until="domcontentloaded"); pg.wait_for_timeout(9000)
    d = pg.evaluate(LOOK); d["errors"] = errs
    json.dump(d, open(out, "w"), indent=1, ensure_ascii=False)
    print(out, "|", d["title"], "| class:", d["cls"], "| on screen:", sum(d["ids"].values()), "of", len(d["ids"]), "| elements:", len(d["all"]), "| errors:", len(errs))
    b.close()
