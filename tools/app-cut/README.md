# How the karaoke PCs' own app was cut out of the ticker's (Jan 1, 2027)

**These are one-time tools, kept as the record of what was done. Don't rerun them:** `karaoke-pc/app/` is the
source now, and it is edited by hand like any other file here.

Until PC version 186 a karaoke PC's phone app was the ticker's own program (`bar-ticker/ticker.py --standin`,
10,838 lines) and the ticker's own pages (`index.html`, 6,133 lines; `play.html`), downloaded from the ticker's
project. Andrew, Jan 1: "Karaoke go should have nothing to do with bar night ticker". So the parts a PC uses were
cut out into `karaoke-pc/app/` (app.py 1,261 lines, index.html about 1,100, play.html about 750) and everything
else was left behind. The cut was done by tools, not by hand, and each step was checked (next folder,
`tools/app-test/`).

## The server: `srv/`
- `make_app.py TICKER.py OUT.py` wrote `app.py` from `ticker.py` as it was at bar-ticker `659cb17`: it takes out
  whole branches, then keeps only what can be reached from the program's start (`cutlib.py`: `drop_branches`,
  `reach_prune`, `set_def`), then renames what is left (`PiKaraoke` -> `Player`, the stand-in -> the app).
- `refs.py`, `../routes.py`: lists of what a file still refers to and which web addresses it answers.

## The page: five rounds
1. `make_page.py` + `shake.js`: the markup of the cards a PC shows, and only the top-level script those need.
2. `round2.py`, `round3.py`, `round4.py` (+ `cut_inner.js`, `drop_unused.js`, `patch_page.py`): boxes a PC's page
   never showed in any state, with the statements that only served them. `drop_parts.py` is the same tool with the
   boxes named on the command line.
3. `round5.py` (app page) and `play5.py` (guests' page): the "is this the ticker or a PC standing in?" switch. It is
   always a PC now, so every such check is folded to what it always was on a PC; the markup only the ticker showed
   goes; the wording no longer mentions the ticker. Every edit is an exact replacement that stops if the text isn't
   found exactly once.
4. `css_prune.js IN OUT standin simple`: style rules that can no longer match anything (an id, class, tag or
   data-attribute the page can't produce), and the two always-on body classes folded out of the selectors.
   `round5_css.py`: the handful of rules a tool can't judge.
- `where.js`, `outline.js`, `deps.js`, `inner.js`: small lookers used along the way.

## What was kept on purpose
- The folder on the PC is still `C:\ProgramData\karaoke\standin`, and the music choice is still kept in
  `standin-mode.json`: the Top 10, the admin PIN and that choice live there, and nothing is deleted on a PC.
- `app.py` still answers `"on"`, `"standin"`, `"juke_on"`, `"follow"` and `"app": "barkaoke"`: only a page left
  open on a phone since before the update reads them.
- `barkaoke.py` still knows how to start `ticker.py --standin`: if `app.py` can't start twice in a row and the old
  copy is still on the disk, it runs that until the player restarts (`app_cmd`, `standin_loop`).
