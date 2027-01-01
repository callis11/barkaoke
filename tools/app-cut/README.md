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

## Round 6 (PC version 187): what nothing used any more
Andrew, Jan 1: "Any unused code can be remove." The guests' page still carried the Spotify jukebox's half of itself
(votes, vote-to-skip, "on Spotify" after the line, the jukebox's own idea tabs and their loader). A PC's page never
showed any of it: with the jukebox or no music picked, a PC's page shows one card saying so.

    node fold.js play.html f1.html round6-fold.json      # SG.mode === "jukebox" is always false here: fold it out
    node drop_unused2.js f1.html f2.html                  # what that left with nothing reading it
    python3 round6_play.py f2.html f3.html                # the rest by exact replacement (stops if a text isn't found once)
    node drop_unused2.js f3.html f4.html && node css_prune.js f4.html f5.html

- `fold.js` (new): folds expressions that are always true or always false out of a page's script and simplifies
  what that leaves (`if (false)` goes, `c ? a : b` picks a side), by splicing the source, so what stays is
  untouched.
- `drop_unused2.js` (new): removes declarations nothing reads, by scope. A top-level name only goes when it appears
  nowhere else in the whole file.
- `css_prune.js`: now also takes `!name` (a class that is never on), and reads classes built inside `${...}`.
  Rerun on the version-186 pages with this fix it removes exactly the same rules as it did then.
- In `app.py`: the answers' `spq`, `asked` and `note` (nothing reads them), `Plays.asked`, two unused names. In
  `barkaoke.py` and `wordfinder.py`: three names nothing referred to (`srv/cutlib.py`'s `prune` finds them).

## What was kept on purpose
- The folder on the PC is still `C:\ProgramData\karaoke\standin`, and the music choice is still kept in
  `standin-mode.json`: the Top 10, the admin PIN and that choice live there, and nothing is deleted on a PC.
- `app.py` still answers `"on"`, `"standin"`, `"juke_on"`, `"follow"` and `"app": "barkaoke"`: only a page left
  open on a phone since before the update reads them.
- `barkaoke.py` still knows how to start `ticker.py --standin`: if `app.py` can't start twice in a row and the old
  copy is still on the disk, it runs that until the player restarts (`app_cmd`, `standin_loop`).
