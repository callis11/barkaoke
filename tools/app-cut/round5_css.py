"""Round 5, last step: the few style rules the automatic clean-up can't judge (pairs that cancel out once the
always-on classes are folded, and comments that explained the ticker's layout).   python3 round5_css.py IN OUT"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
def region(start, end, new):
    global s
    lines = s.split("\n")
    a = [i for i, l in enumerate(lines) if start in l]
    assert len(a) == 1, "%d lines with %r" % (len(a), start[:80])
    b = next(i for i in range(a[0], len(lines)) if end in lines[i])
    lines[a[0]:b + 1] = new.split("\n") if new is not None else []
    s = "\n".join(lines)
region("/* the ticker is off and the karaoke PC is standing in: music and karaoke only */", "body.traveller #favEdit { display:block !important; }", '''  /* the line at the top that says where this app is running */
  #placeBar { margin:0 0 10px; padding:10px 12px; border-radius:12px; background:#f59e0b22; border:1px solid #f59e0b66; font-size:14px; line-height:1.35; }
  /* At home: Karaoke on the TV, Jukebox on the PC and No music, all from the PC itself (Andrew, Dec 29). A travelling
     player ("Karaoke Go") keeps karaoke only; it has its admin parts (.awayOnly) and its own Top 10 to tidy. */
  body.traveller #spMode, body.traveller .homeOnly { display:none !important; }
  #spMode button[data-sc="nomusic"] { grid-column:1 / -1; }
  .awayOnly { display:none; } body.traveller .awayOnly { display:block; }
  #favEdit { display:none !important; } body.traveller #favEdit { display:block !important; }''')
region("  #favEdit, #gameOpts { display:none !important; }", "  #gameOpts { display:block !important; }", None)
region("/* laptop / computer screen: wider page, the ticker preview stays in view", "@media (min-width: 900px) {", '''  /* laptop / computer screen: a wider page */
  @media (min-width: 900px) {''')
region('    .panel[data-panel="message"].on { max-width:760px; }', '    .panel[data-panel="shows"].on { max-width:900px; }', None)
for bad in ("ticker", "standin", "Simple/Everything"):
    css = s.split("<style>")[1].split("</style>")[0]
    assert bad not in css, (bad, [l for l in css.split("\n") if bad in l][:3])
open(dst, "w", encoding="utf-8").write(s)
print("styles tidied: %d lines" % s.count("\n"))
