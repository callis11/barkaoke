"""Round 5 for the guests' page (play.html): it is always the karaoke PC's own page now, so the pretend-ticker demo
(for the copy on GitHub Pages), pick'em (it needs the ticker's scores) and the "is a PC standing in?" check go, and
the wording no longer talks about the ticker.      python3 play5.py IN.html OUT.html"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
n_edits = 0
def sub(old, new, count=1):
    global s, n_edits
    assert s.count(old) == count, "%d of %r" % (s.count(old), old[:90])
    s = s.replace(old, new); n_edits += 1
def region(start, end, new, end_before=False):
    """Replace from the line that has `start` through the line that has `end` (or up to the line before it)."""
    global s, n_edits
    lines = s.split("\n")
    a = [i for i, l in enumerate(lines) if start in l]
    assert len(a) == 1, "%d lines with %r" % (len(a), start[:90])
    b = next(i for i in range(a[0] + 1, len(lines)) if end in lines[i])
    lines[a[0]:(b if end_before else b + 1)] = new.split("\n") if new is not None else []
    s = "\n".join(lines); n_edits += 1

sub('<body class="standin simple">', '<body>')
sub('<button data-v="pick">🏈 Pick\'em</button>', '')
region('<div id="pick" hidden>', '<div id="sing" hidden>', None, end_before=True)
# the demo: a whole <script> of its own
lines = s.split("\n")
a = next(i for i, l in enumerate(lines) if l.startswith("// ---- The shared demo copy (GitHub Pages)"))
assert lines[a - 1] == "<script>"
b = next(i for i in range(a, len(lines)) if lines[i] == "</script>")
del lines[a - 1:b + 1]
s = "\n".join(lines); n_edits += 1

sub('// the ticker restarted or a new game opened: rejoin by name', '// the app restarted or a new game opened: rejoin by name')
sub("// ---- Karaoke: pick a song, it goes in line on the bar's Spotify, the words come up on the ticker ----", "// ---- Karaoke: pick a song, it goes in line on the karaoke PC, the words come up on its TV ----")
sub('$("#app").hidden = v !== "trivia"; $("#sing").hidden = v !== "sing"; $("#pick").hidden = v !== "pick";', '$("#app").hidden = v !== "trivia"; $("#sing").hidden = v !== "sing";')
sub('$("#ttl").textContent = v === "sing" ? "KARAOKE" : v === "pick" ? "PICK\'EM" : "TRIVIA";', '$("#ttl").textContent = v === "sing" ? "KARAOKE" : "TRIVIA";')
sub('  if (v === "pick") { pickPaint(); pickPoll(); }\n', '')
sub('''SG.mode === "jukebox" ? "Your song plays when it's your turn." : "The words show on the ticker when your song comes on."}`;''', '''"Your song plays when it's your turn."}`;''')
sub('"Nothing yet. Every song played down here gets counted on the ticker, so this fills up as you go."', '"Nothing yet. Every song played down here gets counted, so this fills up as you go."')
region("// ---- Pick'em: pick tonight's winners, a point for each one you get right ----", 'if (document.body.classList.contains("standin")) {', None, end_before=True)
region('if (document.body.classList.contains("standin")) {', '  if (saved !== "trivia") view = "sing";', '''{ let saved = null; try { saved = localStorage.getItem("play_view"); } catch (e) {}
  if (saved !== "trivia") view = "sing";                     // a first-time guest lands on the songs''')
sub('// a newer guest page on the ticker: reload quietly when nobody\'s typing', '// a newer guest page after an update: reload quietly when nobody\'s typing')
# a helper nothing calls any more
lines = s.split("\n")
a = next(i for i, l in enumerate(lines) if l.startswith("function tapTwice(btn, label, ms) {"))
b = next(i for i in range(a, len(lines)) if lines[i] == "}")
del lines[a:b + 1]
s = "\n".join(lines); n_edits += 1
body = s.split("</style>")[-1]
for bad in ("pickPaint", "pickPoll", "/api/pickem", "github.io", 'contains("standin")', "ticker"):
    assert bad not in body, (bad, [l[:120] for l in body.split("\n") if bad in l][:3])
open(dst, "w", encoding="utf-8").write(s)
print("%d edits; %d -> %d lines" % (n_edits, open(src, encoding="utf-8").read().count("\n"), s.count("\n")))
