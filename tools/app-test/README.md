# Tests for the karaoke PCs' own app (`karaoke-pc/app/`) and the "Words were off" list

Everything runs on Linux against the REAL `barkaoke.py`, the real `app.py` and pages, and the real word finder's
list code. Only three things are pretend: yt-dlp (`tools/travel-test/fake_ytdlp.py`: "downloads" one of four
90-second test videos), the TV (`tvpage.py` keeps the real TV page open in Chrome so songs really play), and the
word finder's video work (`wf_stub.py` runs the real `wordfinder.py` module with its reading/listening stood in
for, and a pretend arcade-PC helper called DESKTOP-0UQJ73T).

    bash tools/app-test/setup.sh [/path/to/bar-ticker]     # lays it out in /tmp/rig, /tmp/cut, /tmp/wf, /tmp/r5

Needs python3, ffmpeg, node + npm, Playwright with Chrome. The scripts use fixed places and expect this repository
at `/home/claude/barkaoke`.

**The rig scripts stop programs by name** (`pkill -f "barkaoke.py"`, `"app.py --port"`, ...). Run each one on a
command line of its own that doesn't contain those names, or it stops the shell that started it:
`cd /tmp/rig && (bash ./run_pair.sh > run_pair.out 2>&1 < /dev/null)`.

## What to run after changing the app

| What | How | Passing looks like |
|---|---|---|
| The pages' script is sound | `cd /tmp/cut && node lint.js PAGE.html && node es2019.js PAGE.html` | no undefined names, no missing ids, parses as ES2019 |
| The list, in the word finder alone | `python3 /tmp/wf/test_reports.py` | 18 of 18 |
| Home PC: its own app, the list in Chrome | `run_homeonly.sh`, then `python3 /tmp/cut/home_test.py` | 14 of 14 |
| Karaoke Go: report from away, arcade PC redoes it, review, no link home | `run_pair.sh`, then `python3 /tmp/cut/pair_test.py` | 18 of 18 |
| A whole evening through the app's server (85 steps) | `run_side.sh new` (it takes the app from the repository as it is now), then `python3 /tmp/cut/cmp_evening.py OTHER.json /tmp/rig/evening-new.json`. To compare with the version before a change, keep that version's `evening-new.json` under another name first. (`run_side.sh old` makes `evening-old.json` from the ticker's program as it was before Jan 1, 2027, if a copy of it is in `/tmp/rig/standin-old`.) | only the differences you meant: HANDOFF.md, versions 186 and 187, list theirs |
| A guest adds a song through the guests' page | `python3 /tmp/r5/guest_add.py http://127.0.0.1:8101 http://127.0.0.1:5555` | the player's line grows by one |
| A guest taps a song on an idea tab, takes it back, Surprise me | `python3 /tmp/r5/guest_ideas.py http://127.0.0.1:8101 http://127.0.0.1:5555` | 13 of 13 |
| The app won't start -> back to the old program by itself | `run_fallback.sh` | "failed twice: running the older copy", and it answers |
| An update's early stop of the app doesn't count later | `run_reset.sh` | never says "failed twice" |
| Karaoke Go's start-up time | `run_go.sh` | "the phone app answered 0.2 s after the player was started" (the first second) |

## Comparing a page before and after an edit
Put the two versions of `karaoke-pc/app` in `/tmp/r5/before` and `/tmp/r5/after`, start each with
`/tmp/r5/up.sh before 8102 home` (or `travel:karaoke-go`, PIN 4321) while a rig's player runs on 5555, then:

- `snap.py URL OUT.json [PIN]` + `cmp_snap.py A B`: every element on screen, its box and its colours.
- `replay.py record/run/cmp`: presses every control on both pages, with the same recorded answers fed to both, and
  compares what each page sends.
- `gone_check.py URL GONE.txt`: after `css_prune.js` (in `tools/app-cut`), tries every removed style rule on the
  old page in Chrome. None may still match.

Older helpers: `truth.py`, `cmp_truth.py`, `go_truth.py` (what a page shows, without boxes), `scenario.py` (the
85 steps).
