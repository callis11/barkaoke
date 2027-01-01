"""Build the karaoke PCs' own page from the ticker's index.html (one-time cut; the result is then kept by hand).
   python3 make_page.py SRC_index.html OUT.html [--stubs]"""
import json, re, subprocess, sys
src, out = sys.argv[1], sys.argv[2]
STUBS = "--stubs" in sys.argv
L = open(src, encoding="utf-8").read().split("\n")

def block(start):
    tag = re.match(r"\s*<(\w+)", L[start - 1]).group(1)
    depth, i = 0, start - 1
    while True:
        depth += len(re.findall(r"<%s\b" % tag, L[i])) - len(re.findall(r"</%s>" % tag, L[i]))
        if depth <= 0:
            return "\n".join(L[start - 1:i + 1])
        i += 1

def line_of(pat, lo=0):
    return next(i + 1 for i, l in enumerate(L) if i >= lo and re.search(pat, l))

head = "\n".join(L[:line_of(r"^<body>") - 1])
head = head.replace('content="Bar Ticker"', 'content="Bar Karaoke"').replace("<title>Bar Ticker</title>", "<title>Bar Karaoke</title>")
parts = [head, "<body>", '<h1><span id="appName">Bar Karaoke</span></h1>', ""]
parts.append(block(line_of(r'<div id="standinBar"')))
parts.append(block(line_of(r'id="gameCard"')).replace('class="card panel"', 'class="card panel on"', 1))
parts.append(block(line_of(r'id="karaCard"')).replace('class="card panel"', 'class="card panel on"', 1))
if STUBS:   # parts of the ticker's page that the karaoke script still reaches for: kept out of sight until the script is cut too
    parts.append('<div hidden id="oldParts">\n<button id="viewBtn"></button>\n' + block(line_of(r'<div class="tabs" id="tabs"')) + "\n" + block(line_of(r'id="scenes"')) + "\n"
                 + block(line_of(r'id="musicTvCard"')) + "\n</div>")
parts.append(block(line_of(r'id="toast"')))
# script 1: the small helpers for old iPads and cards, without the shared demo
s1 = line_of(r"^<script>$"); demo = line_of(r"^// ---- The shared demo copy", s1)
parts.append("<script>\n" + "\n".join(L[s1:demo - 1]) + "\n</script>")
core = open(sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else "/tmp/cut/core.js", encoding="utf-8").read()
pre = ('document.body.classList.add("standin", "simple");     // (one look: this page is only ever a karaoke PC\'s own app)\n')
parts.append("<script>\n" + pre + core + "\n</script>\n</body>\n</html>\n")
page = "\n".join(parts)
if STUBS:
    page = page.replace("const PLACE = ", "const render = () => {};                                  // (the ticker's page repainted itself here)\nconst PLACE = ", 1)
open(out, "w", encoding="utf-8").write(page)
print("wrote", out, len(page.split("\n")), "lines")
