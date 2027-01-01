"""Round 5 of the page cut: the app page no longer carries the "is this the ticker or a PC standing in?" switch.
It is always the karaoke PC's own app, so every such check is folded to what it always was on a PC, the markup
that only the ticker showed is dropped, and the wording no longer talks about the ticker.

    python3 round5.py IN.html OUT.html

Every edit is an exact, asserted replacement: if the page changed and a piece isn't found exactly once, this stops."""
import re, sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
n_edits = 0


def sub(old, new, count=1):
    global s, n_edits
    assert s.count(old) == count, "%d of %r" % (s.count(old), old[:90])
    s = s.replace(old, new)
    n_edits += 1


def drop_line(part):
    """Remove the one whole line that has `part` in it."""
    global s, n_edits
    lines = s.split("\n")
    hit = [i for i, l in enumerate(lines) if part in l]
    assert len(hit) == 1, "%d lines with %r" % (len(hit), part[:90])
    del lines[hit[0]]
    s = "\n".join(lines)
    n_edits += 1


def region(start, end, new):
    """Replace from the line that has `start` through the line that has `end` (the first one after it)."""
    global s, n_edits
    lines = s.split("\n")
    a = [i for i, l in enumerate(lines) if start in l]
    assert len(a) == 1, "%d lines with %r" % (len(a), start[:90])
    b = next(i for i in range(a[0], len(lines)) if end in lines[i])
    lines[a[0]:b + 1] = new.split("\n")
    s = "\n".join(lines)
    n_edits += 1


# ---------------- markup ----------------
sub('<body class="standin simple">', '<body>')
drop_line('<p class="hint noStandin"')
sub('<p class="hint standinOnly" style="margin:0 0 10px">', '<p class="hint" style="margin:0 0 10px">')
sub('<div class="switch standinOnly" style="margin:0 0 10px">', '<div class="switch" style="margin:0 0 10px">')
sub('📺 Join screen on <span class="noStandin">ticker</span><span class="standinOnly" style="display:none">the TV</span>', '📺 Join screen on the TV')
sub('  <div class="standinOnly"><div style="display:flex;align-items:center;gap:10px;margin:0 0 10px">', '  <div><div style="display:flex;align-items:center;gap:10px;margin:0 0 10px">')
sub('<div id="pcAudio" class="volBox standinOnly">', '<div id="pcAudio" class="volBox">')
drop_line('<div class="lbl noStandin"')
drop_line('<p class="hint" id="pkNote"')                       # (it only ever said where the ticker's LED words were)
sub('<details class="sec" id="gameOpts">', '<details class="sec" id="gameOpts" open>')
sub('<details id="tuneBox" class="volBox" hidden>', '<details id="tuneBox" class="volBox">')
sub('<details id="cornBox" class="volBox" hidden>', '<details id="cornBox" class="volBox">')

# ---------------- script ----------------
drop_line('if (document.body.classList.contains("standin")) { const o = $("#gameOpts"); if (o) o.open = true; }')
region('  call().catch(() => {', '// the shared demo page has no game', '''  call().catch(() => {
    $("#gameCard").innerHTML = '<h2>Trivia game</h2><p class="hint">Trivia isn\\'t answering on the karaoke PC. Give it a few seconds, then reload this page.</p>';
  });''')
drop_line('const driving = !!(kv.on && pk.driving);')
drop_line('$("#pkNote").textContent = pk.words === false')
sub('.catch(() => ({error: "Couldn\'t reach the ticker"}))', '.catch(() => ({error: "Couldn\'t reach the karaoke PC"}))')
drop_line("// the LED words' timing on a slider (Andrew, Dec 14)")

# what plays tonight: painted from the app's answer
region('  const kpaint = () => {', 'keeps the request line fresh even in Jukebox', '''  const kpaint = () => {
    const sp = kv.spotify || {};
    const shown = ["pikaraoke", "jukebox"].includes(sp.mode) ? sp.mode : "";          // "" = No music
    window.volFollow(); window.tuneFollow(); window.cornFollow();
    if (shown === "pikaraoke" && !window._omAt) { window._omAt = 1; window.omLoad(); setInterval(() => !document.hidden && window.omLoad(), 60000); }
    const PKON = sp.mode === "pikaraoke";
    $("#pkBox").hidden = !PKON;
    $("#spModeNote").textContent = (!sp.music_on && shown !== "pikaraoke" ? null : {
      jukebox: "Jukebox on the PC: Spotify is open on the karaoke PC. Pick the music from Spotify on your phone (choose the karaoke PC as the speaker), or with the PC remote below. Guests add songs only in Karaoke.",
      pikaraoke: "Karaoke: the karaoke PC plays, guests add songs with the code on its TV. Put the TV on the PC with the TV's own remote."}[shown])
      || "No music: the karaoke PC is quiet. Pick Karaoke or Jukebox to start again.";
    if (PKON) pkPaint();
    const lit = !sp.music_on && shown !== "pikaraoke" ? "nomusic" : shown === "jukebox" ? "jukepc" : shown;
    document.querySelectorAll("#spMode button").forEach(b => b.classList.toggle("on", b.dataset.sc === lit));
    document.body.classList.toggle("juke", sp.mode === "jukebox");
    clearTimeout(kt);
    kt = setTimeout(() => (document.hidden ? Promise.resolve(kv) : kcall()).then(v => { kv = v; kpaint(); }).catch(() => kpaint()), 4000);''')

# the three music tiles: the PC does each by itself
region("  // the same six as the Home tab's", '    b.classList.remove("flash"); void b.offsetWidth; b.classList.add("flash");', '''  // What's playing tonight: one tap does it all (the mode, Spotify's own app on the PC opened or muted, and which
  // way the PC's sound goes out). There is no Spotify connection here, and nothing switches the TV's input.
  $("#spMode").onclick = async e => { const b = e.target.closest("button"); if (!b) return;
    b.classList.remove("flash"); void b.offsetWidth; b.classList.add("flash");''')
lines = s.split("\n")
a = next(i for i, l in enumerate(lines) if l == '    if (document.body.classList.contains("standin")) {')
assert lines[a + 1].startswith("      // The ticker is off: the karaoke PC does these three by itself.") and lines[a + 2].startswith("      // Spotify connection (it lives on the ticker)")
b = next(i for i in range(a, len(lines)) if lines[i] == "      try { kv = await kcall(); kpaint(); } catch (x) {}")
assert lines[b + 1] == "    }" and lines[b + 2] == "  };"
body = [l[2:] if l.startswith("  ") else l for l in lines[a + 3:b + 1]]               # one level less deep
lines[a:b + 2] = body
s = "\n".join(lines); n_edits += 1
sub('toast("🎤 Karaoke on the TV. The ticker is off, so put the TV on the PC with the TV\'s remote.");', 'toast("🎤 Karaoke on the TV. Put the TV on the PC with the TV\'s remote.");')

# 🔊 the volume box: always this PC's own volume
region('  // 🎛️ straight to the karaoke buttons', '    : "Set the Pyle once to the loudest', '''  // 🔊 the volume box: this PC's own volume, which covers everything it plays (songs, the open mic, its Spotify)
  let volAsked = false;
  const VOL_HINT = "This PC's own volume: everything it plays. Where the sound comes out is just below.";''')
region('    volW = r.what;', '    $("#volLbl").textContent = VOL_NAME[volW]', '    $("#volLbl").textContent = "🖥️ Karaoke PC volume";')
sub('    $("#volN").textContent = known ? r.level + "%" : (volW === "tv" ? "📺" : "🔊");', '    $("#volN").textContent = known ? r.level + "%" : "🔊";')
region('  const volGo = async body => {', '    } catch (e) {}', '''  const volGo = async body => {
    try { const j = await kcall(Object.assign({action: "vol", what: "karaoke"}, body)); kv = j; kpaint(); volPaint(j.vol); } catch (e) {}''')
drop_line('  const volMusic = () => volMode === "pikaraoke"')
sub('    if (volW === "tv" || $("#volSl").hidden) return volGo({step: d});', '    if ($("#volSl").hidden) return volGo({step: d});')
sub('volHold = setTimeout(() => { volHold = setInterval(() => volTap(d), volW === "tv" ? 400 : 90); }, 450); }, stop);', 'volHold = setTimeout(() => { volHold = setInterval(() => volTap(d), 90); }, 450); }, stop);')
region("  // Karaoke with the PC's sound going out HDMI: the TV's own volume does it", '    if (w !== volW) { volW = w; volGo({step: 0}); } };',
       '  window.volFollow = () => { if (!volAsked) { volAsked = true; volGo({step: 0}); } };      // read once; after that it moves when it\'s changed here')

# this PC's own sound
region("  // ---- 🖥️ this PC's own sound (a PC on its own)", '  if (document.body.classList.contains("standin")) {', '''  // ---- 🖥️ this PC's own sound: HDMI or the 3.5 mm jack ----
  {''')
# the old "where the sound comes out" painter only fed the volume box's hide-and-show, which is gone
lines = s.split("\n")
a = next(i for i, l in enumerate(lines) if l.startswith("  // ---- 🔀 where the karaoke PC's sound comes out"))
b = next(i for i in range(a, len(lines)) if lines[i].startswith("  const outPaint = window.outPaint = a => {"))
c = next(i for i in range(b, len(lines)) if lines[i] == "  };")
assert c - b <= 6 and b - a <= 4, (a, b, c)
del lines[a:c + 1]
s = "\n".join(lines); n_edits += 1
sub('tunePaint(j.audio && j.audio.eq); outPaint(j.audio); }', 'tunePaint(j.audio && j.audio.eq); }')

region('  // shown with the karaoke PC\'s controls (and always on a PC running on its own)', '    if (on && !tuneT && !document.hidden && Date.now() - tuneAt > 30000) tuneGo();', '''  // read when the page paints, then now and then
  window.tuneFollow = () => {
    if (!tuneT && !document.hidden && Date.now() - tuneAt > 30000) tuneGo();''')
sub('catch (e) { cornPaint({ok: false, error: "The ticker didn\'t answer."}); }', 'catch (e) { cornPaint({ok: false, error: "The karaoke PC didn\'t answer."}); }')
sub('    if (!document.body.classList.contains("standin") || document.hidden) return;', '    if (document.hidden) return;')
region("    // on Karaoke Go (or any PC standing in) this page's own app serves the remote", '    if ($("#remoteBox").open) f.src = standin ?', '''    // this page's own app serves the remote (on Karaoke Go behind the admin PIN: the PC refuses /remote and its
    // typing from anyone else there: barkaoke 156)
    if ($("#remoteBox").open) f.src = "/remote";''')
region('  window.cornFollow = mode => {', '    if (on && !document.hidden && Date.now() - cornAt > 30000) cornGo();', '''  window.cornFollow = () => {                  // read when the page paints, then now and then
    if (!document.hidden && Date.now() - cornAt > 30000) cornGo();''')
sub('  setTimeout(() => { if (document.body.classList.contains("standin") && !omSt) omGo(); }, 2500);', '  setTimeout(() => { if (!omSt) omGo(); }, 2500);')
region('  kcall().then(v => { kv = v; kpaint(); }).catch(() => {', "The ticker is running older code that doesn\\'t have karaoke yet", '''  kcall().then(v => { kv = v; kpaint(); }).catch(() => {
    $("#karaCard").innerHTML = '<h2>Karaoke</h2><p class="hint">The app on the karaoke PC isn\\'t answering. Give it a few seconds, then reload this page.</p>';''')

# trivia: name that tune was the ticker's (it played through its Spotify connection); the page no longer carries it
drop_line('if (body && body.tune && body.action === "start") toast("Getting songs from Spotify…");')
sub('$("#gameGrown").hidden = !!G.kids || !!G.tune;', '$("#gameGrown").hidden = !!G.kids;')
sub('const gt = G.tune ? "tune" : G.kids ? "kids" : "reg";', 'const gt = G.kids ? "kids" : "reg";')
sub('"(" + [G.tune || G.kids ? "" : {easy:', '"(" + [G.kids ? "" : {easy:')
sub('    G.tune = b.dataset.gt === "tune"; G.kids = b.dataset.gt === "kids"; keep(); paint(); };', '    G.kids = b.dataset.gt === "kids"; keep(); paint(); };')
region('    : call({action: "start", kinds: G.kinds, rounds: G.rounds, secs: G.secs, sets: G.sets, level: G.level, kids: G.kids,', 'tune: G.tune, decades: G.decades',
       '    : call({action: "start", kinds: G.kinds, rounds: G.rounds, secs: G.secs, sets: G.sets, level: G.level, kids: G.kids});')
sub('<div class="ptiles" id="gameType" style="margin-bottom:10px;grid-template-columns:repeat(3,1fr)">', '<div class="ptiles" id="gameType" style="margin-bottom:10px;grid-template-columns:repeat(2,1fr)">')

# the line at the top that says where this app is running: it had the stand-in's name
sub("standinBar", "placeBar", s.count("standinBar"))
sub("standinTxt", "placeTxt", s.count("standinTxt"))

left = [m for m in re.findall(r'classList\.contains\("standin"\)|noStandin|standinOnly|github\.io|volW|volTV|volMode|volMusic|volShow|pcOut|outPaint|\bSI\b|karatick', s.split("</style>")[-1])]
assert not left, left
open(dst, "w", encoding="utf-8").write(s)
print("%d edits; %d -> %d lines" % (n_edits, open(src, encoding="utf-8").read().count("\n"), s.count("\n")))
