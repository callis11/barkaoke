"""The karaoke PCs' guests' page (karaoke-pc/app/play.html), after fold.js has folded SG.mode === "jukebox" to false:
what is left of the Spotify jukebox (votes, vote-to-skip, the "on Spotify" line, the jukebox's own idea tabs and
their loader). A PC's page never showed any of it: with the jukebox or no music picked it shows one card saying so.
    python3 round6_play.py IN.html OUT.html      (round 6, PC version 187: see README.md)"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
def sub(old, new, count=1):
    global s
    assert s.count(old) == count, "%d of %r" % (s.count(old), old[:90])
    s = s.replace(old, new)
def region(start, end, new=None, end_before=False):
    global s
    lines = s.split("\n")
    a = [i for i, l in enumerate(lines) if start in l]
    assert len(a) == 1, "%d lines with %r" % (len(a), start[:90])
    b = next(i for i in range(a[0] + (1 if end_before else 0), len(lines)) if end in lines[i])
    lines[a[0]:(b if end_before else b + 1)] = new.split("\n") if new is not None else []
    s = "\n".join(lines)
# the line: no votes, no Spotify queue after it
sub('      const mine = (r.voters || []).includes(me);\n', '')
region('  if ((SG.spq || []).length) $("#sgLine").innerHTML +=', '    SG.spq.map(t => `<div class="row" style="opacity:.75">')
region('  const b = e.target.closest("button.vote"); if (!b) return;', '  singPoll(); };', '};')
region('$("#sgNow").onclick = async e => { const b = e.target.closest("#sgSkipVote");', '  singPoll(); };')
# the idea tabs: the karaoke ones only
region('  // jukebox mode: songs to just play', '  jrandom: {label: "🎲 Surprise me", note: "Five random songs from a random style. Tap again for more", juke: true},')
region('// which tabs show in each mode (Music tab on the owner\'s phone: Karaoke or Jukebox)', 'const pickRandomGenre = () =>', '''// the tabs of song ideas
const TABS = ["home", "top", "taylor", "faves", "tonight", "country", "duets", "room", "xmas", "decades", "easy", "random"];
let tabsDrawn = false;
let ideaTab = "home", ideaRandom = [], ideaBusy = false, ideaPage = -1;   // -1 = just the first 10''')
region('  if (ideaTab === "asked") return (SG.asked || []).map(', '    return L.map(s => ({track: s.track, artist: s.artist, uri: s.uri}));')
lines = s.split("\n")
i = next(k for k, l in enumerate(lines) if l.startswith('  if (ideaTab === "tonight") return (SG.tonight || []).map('))
assert lines[i - 1] == "  }", lines[i - 1]                    # the closing brace of the genre block that just went
del lines[i - 1]
s = "\n".join(lines)
region('  const mode = "karaoke";', '    $("#sgPickCat").textContent = mode === "jukebox" ? "Put on a song" : "Pick your song";', '''  if (!tabsDrawn) {
    tabsDrawn = true;
    if (!TABS.includes(ideaTab)) { ideaTab = "home"; ideaPage = -1; }
    $("#sgTabs").innerHTML = TABS.map(k => `<button data-k="${k}">${IDEAS[k].label}</button>`).join("");''')
# (the card's heading: the page's own "Pick your song", then kindPaint's, as before; the jukebox's "Put on a song" is gone)
region('  const gk = IDEAS[ideaTab].genre ||', '    : ideaTab === "asked" ? "Nothing requested yet.', '  const empty = 0 ? ""')
sub('''  const empty = 0 ? ""
    : ideaTab === "home" ?''', '''  const empty = ideaTab === "home" ?''')
sub('''  if (b.dataset.k === "random" || b.dataset.k === "jrandom") ideaRandom = [];
  if (b.dataset.k === "jrandom") pickRandomGenre();
''', '''  if (b.dataset.k === "random") ideaRandom = [];
''')
# tapping an idea: it is always the karaoke PC's own search (there is no Spotify song to take as it is)
sub('    let pick = s.uri && !(SG && SG.pk) ? s : null;          // karaoke PC: find this song\'s karaoke version / music video first', '    let pick = null;                                        // find this song\'s karaoke version / music video first')
sub('    if (!pick && SG.pk) {                                   // already on the karaoke PC with its words checked: no search, no wait', '    if (!pick) {                                            // already on the karaoke PC with its words checked: no search, no wait')
sub('`Couldn\'t find that one${SG.pk ? "" : " on Spotify"}. Try searching above.`', '"Couldn\'t find that one. Try searching above."')
body = s.split("</style>")[-1]
for bad in ("jrandom", "GEN[", "loadGenre", "pickRandomGenre", "ideaRandomGenre", "SG.spq", "SG.asked", "button.vote", "sgSkipVote", "tabsMode", "juke:", ".genre", "on Spotify"):
    assert bad not in body, (bad, [l[:120] for l in body.split("\n") if bad in l][:3])
open(dst, "w", encoding="utf-8", newline="\n").write(s)
print("jukebox leftovers gone: %d lines" % s.count("\n"))
