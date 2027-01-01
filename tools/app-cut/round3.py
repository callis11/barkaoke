"""Second cut: parts of the music card that a karaoke PC's own app never shows (hidden by its rules in every state)."""
import re, subprocess, sys, json
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
L = s.split("\n")
def block(start):
    tag = re.match(r"\s*<(\w+)", L[start - 1]).group(1); depth, i = 0, start - 1
    while True:
        depth += len(re.findall(r"<%s\b" % tag, L[i])) - len(re.findall(r"</%s>" % tag, L[i]))
        if depth <= 0: return i + 1
        i += 1
script_at = next(i for i, l in enumerate(L) if l.strip() == "<script>")
gone_ids, kill = set(), set()
def drop_block(pat):
    st = next(i + 1 for i, l in enumerate(L[:script_at]) if re.search(pat, l) and i not in kill)
    en = block(st)
    for i in range(st - 1, en):
        kill.add(i); gone_ids.update(re.findall(r'\bid="([^"]+)"', L[i]))
    return en - st + 1
n = 0
for pat in (r'id="pkSync"', r'id="gameTuneBox"',
            ):
    n += drop_block(pat)
# single elements inside kept lines
text = "\n".join(l for i, l in enumerate(L) if i not in kill)
def cut_re(pat, count=1):
    global text
    found = re.findall(pat, text, re.S)
    assert len(found) == count, (pat[:50], len(found))
    for f in found: gone_ids.update(re.findall(r'\bid="([^"]+)"', f if isinstance(f, str) else f[0]))
    text = re.sub(pat, "", text, flags=re.S)
cut_re(r'\n\s*<button data-gt="tune">.*?</button>')
cut_re(r'\n\s*<div hidden><input type="checkbox" id="gameTune"></div>')
cut_re(r'\n\s*<p class="hint" id="tvMsg"[^>]*></p>')
cut_re(r'\n\s*<div style="display:none;align-items:center;gap:10px;margin-top:10px"><span>🔉</span><input type="range" id="pkVol"[^\n]*')
print("html lines dropped:", n, " ids gone:", len(gone_ids))
parts = re.split(r"(<script>\n|</script>)", text)
# parts: [html, "<script>\n", s1, "</script>", mid, "<script>\n", s2, "</script>", tail]
s2 = parts[6]
open("/tmp/cut/r2-in.js", "w", encoding="utf-8").write(s2)
open("/tmp/cut/r2-page.html", "w", encoding="utf-8").write(text)
r = subprocess.run(["node", "/tmp/cut/cut_inner.js", "/tmp/cut/r2-in.js", "/tmp/cut/r2-out.js", ",".join(sorted(gone_ids)), "/tmp/cut/r2-page.html"], capture_output=True, text=True, cwd="/tmp/cut")
print(r.stdout.strip(), r.stderr.strip()[:300])
parts[6] = open("/tmp/cut/r2-out.js", encoding="utf-8").read()
open(out, "w", encoding="utf-8").write("".join(parts))
json.dump(sorted(gone_ids), open("/tmp/cut/r2-gone.json", "w"))
