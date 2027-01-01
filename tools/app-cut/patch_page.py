"""Hand edits on top of the automatic cut: old PiKaraoke code out, leftovers tidied, wording for a karaoke PC's own app."""
import re, sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
n_edits = 0
def sub(old, new, count=1):
    global s, n_edits
    c = s.count(old)
    assert c == count, "expected %d of %r, found %d" % (count, old[:70], c)
    s = s.replace(old, new); n_edits += 1
def rsub(pat, new, count=1, flags=re.S):
    global s, n_edits
    c = len(re.findall(pat, s, flags))
    assert c == count, "expected %d of /%s/, found %d" % (count, pat[:70], c)
    s = re.sub(pat, new, s, flags=flags); n_edits += 1

# --- the page is only ever a karaoke PC's own app
sub("<body>", '<body class="standin simple">')
sub('document.body.classList.add("standin", "simple");     // (one look: this page is only ever a karaoke PC\'s own app)\n', "")
sub('''    [...document.querySelector("h1").childNodes].forEach(n => { if (n.nodeType === 3 && /Bar Ticker/.test(n.textContent)) n.textContent = n.textContent.replace(/Bar Ticker( Pi)?/, PLACE); });\n''',
    '''    $("#appName").textContent = PLACE;\n''')
# --- old PiKaraoke: the search box that opened the old player's own page, and every "is it our player" branch
rsub(r'    <button class="btn" id="pkFind"[^\n]*\n    <div id="pkFrameBox"[^\n]*\n[^\n]*<iframe id="pkFrame"[^\n]*\n    </div>\n    <p class="hint" id="pkHttps"[^\n]*\n    <a id="pkOpen"[^\n]*\n', "")
sub('(pk.app === "barkaoke" ? "✅ Connected to the karaoke PC" : "✅ Connected to PiKaraoke")', '"✅ Connected to the karaoke PC"')
sub('const q = pk.queue || [], ours = pk.app === "barkaoke";', "const q = pk.queue || [];")
sub('$("#pkWrong").hidden = !(ours && n && n.id);', '$("#pkWrong").hidden = !(n && n.id);')
sub("paused: !!(n && n.paused), q: ours ? q : []};", "paused: !!(n && n.paused), q};")
sub('''${it.status === "getting" && !ours ? ` (getting it ${it.progress ? it.progress + "%" : "ready"})` : it.status === "failed" ? " (couldn't get it)" : ""}''', '''${it.status === "failed" ? " (couldn't get it)" : ""}''')
sub('if (ours && it.status !== "failed") t.insertAdjacentHTML', 'if (it.status !== "failed") t.insertAdjacentHTML')
sub("if (ours && it.id) d.insertAdjacentHTML", "if (it.id) d.insertAdjacentHTML")
sub('    $("#pkSearch").hidden = !ours;\n    $("#pkFind").hidden = ours || $("#pkFind").hidden; $("#pkOpen").hidden = ours;\n    $("#pkVer").hidden = !(ours && n);\n    $("#pkSwitch").hidden = $("#pkRestart").hidden = !(ours && n);\n    if (ours && n) {',
    '    $("#pkSearch").hidden = false;\n    $("#pkVer").hidden = !n;\n    $("#pkSwitch").hidden = $("#pkRestart").hidden = !n;\n    if (n) {')
rsub(r'    const url = \(pk\.url \|\| ""\)\.replace\(/\\/\+\$/, ""\);\n    \$\("#pkOpen"\)\.href = url \+ "/";\n    const secure = [^\n]*\n    \$\("#pkHttps"\)[^\n]*\n    // The old PiKaraoke search box[^\n]*\n    // a white box[^\n]*\n    if \(ours && !\$\("#pkFrameBox"\)[^\n]*\n', "")
rsub(r'  \$\("#pkFind"\)\.onclick = \(\) => \{\n    const f = \$\("#pkFrame"\)[^\n]*\n[^\n]*\n[^\n]*\n[^\n]*\n  \};\n', "")
# --- leftovers of the ticker's Spotify / mic set-up that the automatic cut left without a use
rsub(r"    const dr = mic\.drift \?[^\n]*\n", "")
rsub(r'    const wtxt = !mic\.ok \|\| !mic\.sync \? "" :\n(?:      [^\n]*\n){5}', "")
sub("    const off = kv.offset || 0;\n", "")
rsub(r'  const sq = new URLSearchParams\(location\.search\)\.get\("spotify"\);\n', "")
# --- the music tiles: on a PC's own app only its three are left (the rest went to the ticker's page or its Spotify)
rsub(r'(      try \{ kv = await kcall\(\); kpaint\(\); \} catch \(x\) \{\}\n)      return;\n    \}\n    const home = document\.querySelector\(`#scenes[^\n]*\n    if \(home\)[^\n]*\n    kv = await kcall\(\{action: "mode", mode: b\.dataset\.sc\}\); kpaint\(\);\n    toast\(\{off:[^\n]*\n',
     r"\1    }\n  };\n")
# --- wording on a PC's own app
sub('🎤 <b>No ticker here.</b> Music, karaoke and trivia are running from the karaoke PC, and guests use the code on its TV. At home, everything else comes back by itself when the ticker is on again.',
    '🎤 <b>Karaoke PC.</b> Music, karaoke and trivia are running from this PC, and guests use the code on its TV.')
sub('"Nobody\'s joined yet. Everyone goes to ticker.local/play and types a name."', '"Nobody\'s joined yet. Everyone scans the code on the TV and types a name."')
open(out, "w", encoding="utf-8").write(s)
print("edits:", n_edits, " lines:", s.count("\n"))
