# Handoff: Barkaoke, the karaoke PC system (its own repository since Dec 12, 2026)

> **Read first:** `STATUS.md` — one page of what is true right now. This file is the full history.


Start here in a new chat. Andrew wants direct recommendations based on numbers, research first, and everything
tested before it's called working. Plain English to him, lead with the answer, say what was tested and what was not.

## THE MOVE (Dec 12, 2026) -- read this first

Andrew, 2:14 am: the karaoke PC "has turned into its own thing ... should be able to live on its own ... I want my
set up to be all integrated but also live on its own." 8:10 am: "For my personal set up the ticker is fine to host
everything, if I take the karaoke pc to a friend's I want to be able to work without ticker app."

So the karaoke system moved here from `callis11/bar-ticker`, with its history. **This repository is now the one
place for karaoke PC code.** PC version at the move: **101** (the numbering carries on from bar-ticker's).

- **Rules, unchanged except for the place:** fetch `main` right before committing (two chats work on this); push a
  `claude/...` branch, merge it into `main` yourself, then TELL Andrew what changed and what version (he said:
  "update everything, not ask, just inform"). Raise `karaoke-pc/pc-version.txt` HERE for any PC change (the file has
  no line break at the end: write it with `printf`). No force-push. Andrew types passwords himself. Never forward
  router ports. Nothing is deleted on the PC. Update this file after every change.
- **A chat that only has bar-ticker attached must add this repository to its session first** (`callis11/barkaoke`).
- **(Jan 1, 2027, PC version 186: this bullet is history. The PCs' phone app is now `karaoke-pc/app/` here.)**
- **What did NOT move:** the phone remote and the guest page (`index.html`, `play.html`) and `ticker.py`, which also
  serves them on the PC when there is no ticker ("stand-in"), plus `pictures.py`, icons and fonts. They are the
  ticker's and stay in bar-ticker; `apply.ps1` here still downloads them from there. A change to the phone pages
  is a bar-ticker change (the Pi takes it in 2 minutes; the PC's own copy only at its next `apply.ps1` run, so
  raise the number here too when the PC needs it). Making the remote this repository's own is the next step.
- **How the PC was switched** (bar-ticker's `tools/move-to-barkaoke/` has the script and the full procedure):
  1. bar-ticker's `karaoke-pc/apply.ps1` became a hand-over: it reads `apply.ps1` from here, checks it with
     PowerShell's own parser, and runs it. If it can't, it stops with an error and the PC stays as it was.
  2. `apply.ps1` here installs `sync.ps1` (parser-checked first; the old one is kept as `sync-before-move.ps1`).
     The new `sync.ps1` checks THIS repository every 15 minutes and keeps everything `apply.ps1` prints in
     `update.log`. Its second half still watches bar-ticker's `karaoke-pc/pc-version.txt` as a safety net: if that
     number ever changes from what it was on the first run (`version-old-home.txt`), the PC runs bar-ticker's
     `apply.ps1` again. That is how to send a repair if this repository can't be reached.
  3. The helper on the gaming PC downloads bar-ticker's frozen `fastvoice.py` at every start; that copy fetches
     this repository's `fastvoice.py` and runs it instead (`new_home()`), and watches the number here.
- **Has the switch worked? Check, in this order:**
  1. `C:\ProgramData\karaoke\update.log`: "applying version 101", then "sync.ps1 replaced: this PC now checks
     github.com/callis11/barkaoke for updates", then "done". "error: the new home's apply.ps1 ..." means the
     hand-over refused (the PC is untouched and tries again every 15 minutes).
  2. The files `sync-before-move.ps1` and, 15 minutes later, `version-old-home.txt` exist in `C:\ProgramData\karaoke`.
  3. THE PROOF: the next version pushed HERE (and only here) reaches the PC. `http://localhost:5555/api/info` ->
     `version`, also small in a corner of the TV. From that update on, `update.log` holds what `apply.ps1` printed
     (the firewall lines, "apply: ok ...").
  4. The gaming PC's `C:\ProgramData\karaoke-helper\helper.log`: "moved: running the copy from
     github.com/callis11/barkaoke".
- **Not tested before the move:** anything on Windows. PowerShell could not be run in the cloud workspace, so the
  three scripts (`sync.ps1`, the hand-over, the part of `apply.ps1` that installs `sync.ps1`) were proofread and
  syntax-checked with `tools/ps-check.py` only. What protects the PC: the hand-over and the install step both ask
  PowerShell's own parser on the PC before they replace anything, and a mistake there leaves the old updater in
  place and still watching the old address.
- **Next: MAKING THE CODE PRIVATE. The whole job is written up in `TASK-private.md` (findings, plan, what is not
  decided). NOT started; nothing is private.** Andrew, 8:18 am Dec 12: "Once all done, I'll pay for Pro to get code
  private but keep sites going." 9:05 am: "The account is now pro" (he was away from home, so nothing could be
  checked or typed on the devices). Three things stand between today and a safe flip: (1) the karaoke PC, the gaming
  PC and the Pi all download without a login and each needs a read-only key first; (2) bar-ticker's website
  publishes the WHOLE repository from its top folder (`callis11.github.io/bar-ticker/ticker.py` hands out the
  program), so the site must be cut down to its pages first or private hides nothing; (3) ParlayLabs needs
  its own three fixes first (its timer reads a file from the repository with no login and would stop at once; its
  980 automatic runs a week stop being free; its website also publishes everything). Andrew, 9:10 am: "Want all
  repositories code private. But sites open." So all three go private, in the order in that file. This chat was
  not allowed to write to the ParlayLabs repository: that Project's own chat has to be told (Andrew was asked to
  pass it on). Step 0 of the job is seeing that the move worked.
- **Andrew, 10:11 am Dec 12: "On version 101."** So the hand-over worked: only this repository's `apply.ps1` writes
  the number the player shows, so the PC's old `sync.ps1` ran bar-ticker's hand-over, which ran `apply.ps1` from
  here. Not shown by that number: whether `sync.ps1` was replaced and whether the new one works.
- **Version 102 (extra-effort chat, ~10:20 am Dec 12) IS THE PROOF, and it exists only in this repository
  (bar-ticker's number stays 101). If the PC reaches 102, the new `sync.ps1` works.** What it adds, in
  `barkaoke.py`: **`http://localhost:5555/api/updates`** (`updates_view()`), a page that shows what updates did on
  the PC without a PowerShell window: `version` / `installed`, `checks` (which repository `sync.ps1` on the PC
  looks at: want `callis11/barkaoke`), `keeps_what_updates_print` (want true), `old_sync_kept` (want true:
  `sync-before-move.ps1` is there), `old_address_number` (want 101, written by the safety net on the new
  `sync.ps1`'s first run), `log` (the last 80 lines of `update.log`; from 102 on it holds everything `apply.ps1`
  prints, so the five "firewall: ..." lines and "apply: ok" should be there) and `firewall` (`firewall.txt`).
  Tested here with the real player on made-up files: a PC that hasn't moved (`checks` callis11/bar-ticker), one
  that has, a log written two bytes a letter, files missing. NOT tested: Windows.
  **FIRST CHAT (or Andrew, on his phone at home: `http://karaoke.local:5555/api/updates`): write what it shows
  under this line.** If the PC stays on 101 for more than half an hour: the new `sync.ps1` is not doing its job;
  see "If it goes wrong" in bar-ticker's `tools/move-to-barkaoke/README.md` (a repair goes through the old address).
  Also still to read for 99 and 100: `http://localhost:5555/api/standin?test=1` (want `ok` true).

Everything below the line is bar-ticker's handoff as it stood at the move: karaoke and ticker notes together, the
history of how this was built. New karaoke notes go ABOVE the line. Ticker notes carry on in bar-ticker's HANDOFF.md.

---

# Handoff: bar ticker + karaoke PC (as of Dec 12, 2026, 8:55 am)

Start here in a new chat. Andrew wants direct recommendations based on numbers, research first, and everything tested before it's called working.

## v187 (Jan 1, 2027, 3:30 pm) -- unused code removed (no change to what the PCs do)

Andrew, Jan 1, 1:30 pm, after the v186 report said a few dormant leftovers remained: "Any unused code can be
remove. Ticker needs to play words or what song is on". The ticker's half (the big one: its stand-in mode and
plain-PiKaraoke support are gone, and the sign now names the song when "Words" is picked and a song has none) is
in `callis11/bar-ticker` HANDOFF, same date. Here:

- **The guests' page (`karaoke-pc/app/play.html`, 746 -> 689 lines):** the Spotify jukebox's half of it is gone:
  👍 votes and "Vote to skip", "Then on Spotify:" after the line, the jukebox's own idea tabs (Most requested, the
  eleven styles, its Surprise me) and their loader. A PC's page never showed any of it: with the jukebox or no
  music picked it shows one card saying so, and that card is unchanged. The twelve karaoke idea tabs are as they were.
- **`karaoke-pc/app/app.py` (1,261 -> 1,254):** the answers no longer carry `spq`, `asked` (guests' page) or `note`
  (app page): no page reads them, including a page left open from before. `Plays.asked` and two unused local names
  went with them. Still answered for a page left open since before 186: `"on"`, `"standin"`, `"juke_on"`,
  `"follow"`, `"app": "barkaoke"` and `"words": false` (the old page took a missing `words` to mean "a sign is
  showing the words").
- **`barkaoke.py`:** `WIFI_LOCK` (1 line). **`wordfinder.py`:** `shift_from_words`, `g_rank` (6 lines). Nothing in
  the repository referred to any of the three. `fastvoice.py`, `voicealign.py`: nothing unused found.
- **Kept on purpose, still not "unused":** the fall-back to the old copy of the app on the PC's disk
  (`ticker.py --standin`, in `app_cmd` / `standin_loop`): it is the safety net until 186+ has been seen working
  on both real PCs. Take it out after that. The "that button is for the jukebox" answer in `app.py` (an old page
  left open can still send a vote). The folder name `standin` and `standin-mode.json` on the PC (nothing is
  deleted on a PC).
- iPad copies rebuilt (`tools/ipad/build.py --check`: up to date). `apply.ps1`, `sync.ps1`: not touched.
- **How:** `tools/app-cut/`, "Round 6": `fold.js` (new), `drop_unused2.js` (new), `round6_play.py`, `css_prune.js`.

**Tested (sandbox, `tools/app-test/`, all on the final files):**
- Home PC's app in Chrome: 14 of 14. Karaoke Go end to end (report from away, arcade PC redoes it, review):
  18 of 18. The list in the word finder: 18 of 18.
- New `guest_ideas.py`: a guest taps a song on an idea tab and it is in the player's line, ✕ Remove takes it back
  out, Surprise me gives a new five, a tab name saved by an older page opens the first tab: 13 of 13, and the same
  13 on the page as it was. `guest_add.py` (the search box): the line grows by one.
- Guests' page, old against new in Chrome, six idea tabs and the "karaoke is off" card: the same elements, boxes and
  colours (two tabs differed only because the two test copies had counted different plays). Every control pressed
  with the same recorded answers: 51 presses each, the same things sent. The four removed style rules matched
  nothing on the old page.
- The 85-step evening, 186 against 187: the only differences are the three removed fields, a time stamp, the
  sandbox's free memory, and one step where the pretend word finder happened to be running this time.
- The app won't start -> the old copy by itself (62 s, as before). An update's early stop doesn't count later.
  Karaoke Go's app answers 0.2 s after the player starts.
- **NOT tested:** on Windows, on either real PC, with the real arcade PC. Whether 185 or 186 ever installed on the
  PCs is still not known; 187 installs the same way (check below is the same as 186's, with `version` 187 and
  `code` 10faf092c9).

## v186 (Jan 1, 2027, 1:45 pm) -- the karaoke PCs have their OWN app (nothing from the ticker's project); "Words were off" is a real list

Andrew, Jan 1, 11:12 am: "Get the code cleaned up". Then: "Karaoke go should have nothing to do with bar night
ticker, it has to be on for the app to open"; "Should only look for songs to play from karaoke pc and arcade pc";
"Also if I hit the words are off does that go into a Que to be checked and fixed". Asked three things, his answers:
separation = **"Fully its own app"**; song sources = **"Leave it as it is"** (nothing changed there); words off =
**"Yes, build the list"**, then: "'Words were off' becomes a real list that also works from Karaoke Go and get sent
back to arcade pc and redone and reviewed".

### 1. The PCs' own app: `karaoke-pc/app/`
- **Before:** a PC's phone app was the ticker's program (`bar-ticker/ticker.py --standin`, 10,838 lines, needs
  Pillow) and the ticker's pages (`index.html` 6,133 lines, `play.html`), downloaded from bar-ticker by apply.ps1.
- **Now:** `karaoke-pc/app/` here: `app.py` (1,261 lines, standard Python only), `index.html` (1,094), `play.html`
  (746), their old-iPad copies, manifests, icons, `trivia.json`. apply.ps1 installs them from THIS repository at the
  same commit as everything else (`$REF`), into the same folder as before (`C:\ProgramData\karaoke\standin`: the
  Top 10, the admin PIN and the music choice live there, so the name stays). **Nothing of the app comes from
  bar-ticker any more.** The Spotify-words engine's two files (`ticker.py`, `pictures.py` from bar-ticker) are now
  fetched only on a home PC where that engine is switched on (`engine\on.txt`), never on a traveller.
- **The player** (`barkaoke.py`: `app_cmd`, `standin_loop`) starts `app.py --port 8080 --place home` or
  `--place travel:<name>`. A travelling player starts it at once (`STANDIN["up"]` begins as `not HOME`); before, it
  waited three failed looks for a ticker. Measured here with no link home: old, the app answered after 30.7 s and
  the front door pointed at a ticker until then; new, player, app and front door all answer in the first second.
  A travelling player never looks for the ticker (that was already so: `ticker_answers()`).
- **Safety net:** the ticker's old files stay on each PC (nothing is deleted there). If `app.py` stops within 25 s of
  starting twice in a row and `ticker.py` is still in the folder, the player runs `ticker.py --standin` until its
  next restart and logs "the phone app failed twice". One early stop does not count once the app has then run 60 s
  (apply.ps1 itself stops the app once, right after the player restarts, to swap in the new files).
  `/api/standin?test=1` now says which `"program"` it started and accepts either (`data-place=` on the page).
- **How it was cut** (tools, not by hand; `tools/app-cut/README.md`): the server by reachability from the
  program's start; the page in five rounds. The last round removed the "is this the ticker or a PC standing in?"
  switch from the pages (always a PC now), the GitHub-Pages demo, pick'em (needs the ticker's scores), name that
  tune (the ticker's Spotify), the report-cards box (a PC's page never showed it), 275 style rules that could no
  longer match anything, and every mention of the ticker in what a person reads. `app.py` is hand-edited from now
  on; the tools are the record.
- **What a person sees differently:** the title is "Bar Karaoke" at home (the place's name on a traveller);
  "Put the TV on the PC with the TV's own remote" without "With the ticker off"; in Jukebox the note ends "Guests
  add songs only in Karaoke"; trivia's three questions with é / ° can no longer come out as "PokÃ©mon", "212Â°F"
  (Windows reads a text file its own way unless told; the file is read as UTF-8 now. Not checked whether his PCs
  showed it). Everything else on the page is where it was.
- **Rule change:** a change to the PCs' phone pages is made HERE (`karaoke-pc/app/`), then
  `python3 tools/ipad/build.py` for the iPad copies, then the number. No 6-minute wait: the PCs take the app from
  the same commit as the player. A change to the ticker's own app is still a bar-ticker change, and no longer
  reaches the PCs.

### 2. "Words were off" is a list (`wordfinder.py`; the answer to his question was "no, it wasn't")
- **Before:** at home the button made the word finder redo that song's words once; nothing was kept, nobody was
  told how it came out, and nothing asked a person to check. On Karaoke Go away from home it could not work at
  all: the page asked `karaoke.local:5556` from the phone (the bar PC's name), and the travelling player's own
  word port had no `/redo` (read from the code, not seen on his phone: a tap on New Year's Eve did nothing).
- **Now, the word finder keeps `reports.json` beside itself.** `/redo?file=&from=<place>` adds a row (what the words
  were: line count, source, grades) BEFORE the saved words are thrown away, and the song goes first in line. The
  worker's `reports_step()` walks each row: `redoing` (words found again) -> `timing` (a sing-along's voice timing:
  first in the fast line, which is the arcade PC's when its helper is on; the row records `by`, e.g. "the arcade
  PC (DESKTOP-...)") -> `done`, with how far the lines moved and whether it passes its check now. Then it **waits
  for a person**: 👍 Fixed closes it (kept two weeks), 👎 Still off sends a sing-along round once more the slow,
  careful way (`VA_HAND` / `VA_FIRST`) and a karaoke version to be read again from the start, ✕ takes it off.
  A second report of the same song is one row with a count and both places. `/reports` (+ `mark=ok|off|drop&file=`)
  is the list; `/status?grades=1` carries it too. The list survives a restart.
- **From Karaoke Go:** its word port answers `/redo` and `/reports` by asking home (`travel_redo`,
  `travel_reports` -> home's `/api/remote/redo`, `/api/remote/reports`). With no link home the report is kept in
  `<songs>\words\reports-to-send.json` and sent by `travel_loop` when home answers ("👎 Saved. It goes home as soon
  as home answers", "1 waiting to go home"). A row home's word finder doesn't know is dropped; if home answers
  but its word finder doesn't, the report waits.
- **In the apps:** a phone only ever asks the app (`/api/wf?words= | redo= | reports=1 | mark=`), never port 5556
  itself, so the playing song's report card (Words / On time) now shows on a PC's own app too. On a traveller
  `redo` and `mark` need the admin PIN (403 without). The list sits under the playing song: "👎 Words were off:
  1 to check · 1 being redone". The same list is on the ticker's app at home (bar-ticker 55b484f, its HANDOFF Jan 1).
- **"Should only look for songs to play from karaoke pc and arcade pc": left exactly as it is**, his choice.

### Tested (sandbox; real `barkaoke.py`, real `app.py` and pages, real list code; `tools/app-test/README.md`)
- The list in the word finder alone: 18 of 18. Home PC's own app in Chrome: 14 of 14. Karaoke Go end to end
  (report away -> home's list marked "from Karaoke Go" -> "Redone by the arcade PC ... the lines moved about 0.7 s"
  -> Fixed / Still off / ✕ -> home switched off: report kept, "1 waiting to go home" -> home back: it arrives by
  itself): 18 of 18. The ticker's app: 12 of 12.
- An 85-step evening through the server, old program against new: 77 answers identical. The 8 that differ, all
  meant: a jukebox button and a guest's add while karaoke is off now say so in plain words; TV volume asked of a
  PC says "Only this PC's own volume can be changed from here"; an unknown button is refused (400) instead of
  ignored; the ticker's own two pages (`/api/state`, `/api/party`) aren't there (404); memory figures; a time stamp.
- The pages before and after the last clean-up, in Chrome, home and Karaoke Go, idle and playing: every element
  on screen in the same place with the same colours (about 300 each), except the wording above. Every control
  pressed on both (115 on the home page, 116 on Karaoke Go's, 57 on the guests' page) with the same recorded
  answers: they send the same things, except that starting trivia no longer sends the name-that-tune settings.
  All 300 removed style rules tried on the old page through a trivia game and a song search: none matched anything
  but the parts removed on purpose. A guest added a song through the new guests' page and it joined the line.
- The safety net, as it would be on a PC after the update (the NEW pages beside the OLD program): a broken `app.py`
  -> back to `ticker.py --standin` after two tries (62 s), and the new pages work on it (0 script errors).
  An early stop, 80 s of running, another early stop: stays on `app.py`, never "failed twice".
- `tools/ps-check.py` on apply.ps1: 0 problems (parser only: PowerShell was not run). iPad copies: build `--check`
  up to date, both load with 0 errors.
- **NOT tested:** on Windows or on either PC; the word finder's real video work with the list; the real arcade PC
  helper (a pretend one stood in); the Pi. **Not known:** whether v185 ever went in.

### Not done (next)
- bar-ticker still carries `--standin` and the stand-in branches of its pages (unused by an updated PC).
- `app.py` still has dormant pieces from its origin (a `"words"` / `"note"` in the player's status, `trivia_web`,
  the `spotify` wrapper around the music choice); the guests' page still has its `SG.pk` checks and Spotify-style
  idea tabs. They do nothing wrong; folding them is the next clean-up round.
- `/api/info` is still heavy (v185's note). The list has no "play it for me to check" button: he checks by
  singing it again.
- The list is only shown to a person who opens the app: nothing pushes "3 songs to check" at him.

## v185 (Dec 31, 11:07 pm) -- no player change: the PCs' copies of the app stop falling back to the old PiKaraoke view

New Year's Eve, party running on Karaoke Go. Andrew, 9:26 pm: "Current karaoke song is way off" (told: switch to the
karaoke version, 🔁 Wrong version, or 👎 Words were off; which song was never said). 10:42 pm: a screenshot of the
app (192.168.4.95, "Karaoke Go Top 10" on it): a big white box under "✕ Close song search", the line reading
"(getting it 78%)" with no ⬆ 🔁 ✕, "What is this". 10:43: "Karaoke go has nothing to do with it". 10:47: "Yes,
it's messing everything up.. create a clean version".
- **Cause (from the code, reproduced in the sandbox; NOT seen on his PC):** the app's side (bar-ticker's
  `PiKaraoke.poll()`) learned which player it talks to only from this player's `/api/info`, once a minute, 2 s
  limit, and took ANY failure for "a plain PiKaraoke". `/api/info` is heavy here (`have()` for every song, twice;
  `mem_info()` walks every process), so a busy PC misses 2 s, and the app drops to its old PiKaraoke view: no
  Add a song box, no Karaoke / Sing along switch, no Wrong version, no ⬆ 🔁 ✕, the old white "Find & add songs"
  box, and on the guests' page no karaoke / sing-along choice. He was right that it is not a Karaoke Go thing:
  the bar PC's copy and the ticker's had the same hole.
- **Fix (bar-ticker, its HANDOFF Dec 31, 11 pm; commit 659cb17):** the player's own `/now_playing` answer says
  which player it is (`holding_file` / `alt_ready`), a slow or failed `/api/info` changes nothing, a stand-in
  starts as `barkaoke`, and the old search box closes itself. This bump only makes apply.ps1 download the new
  ticker.py / index.html for the PCs' copies (bar-ticker pushed 11:00:47 pm, number raised 6 min later).
- **Tested (sandbox, bar-ticker `tools/which-player-test/`):** a pretend player taking 5 s over `/api/info`: old
  app `pikaraoke` for as long as it ran (135 s), new `barkaoke` from second 3; a plain PiKaraoke still reads
  `pikaraoke`; Chrome at phone size: old page = his screenshot, new page = the normal view. NOT tested on a PC.
- **When it goes in:** at the PC's first 15-minute check with nobody's song playing or waiting (after 3 hours of
  waiting it goes in anyway), or at once with 🔄 Update on the admin page (v183, still untried on a real PC). The
  player restarts for the update; the line is kept (line.json).
- **Not done (next):** make `/api/info` light or give the app a light "who are you" page: `standin_place()` in
  bar-ticker (3 s limit) still needs `/api/info` for the place name and the PIN, and home's check of a traveller
  uses it too. Not known: how long `/api/info` really takes on Karaoke Go (nobody has timed it).
- **Still open from tonight:** which song was "way off" and whether it was the words or the upload.

## v184 (Dec 31, 5:10 pm) -- the player draws its own mouse pointer when the phone pad is used (a PC with no mouse)

Andrew, 4:44 pm, at the cottage: "Karaoke go has no mouse", then "It like recognize it but can't see it". Karaoke
Go's history shows what he was doing: ESPN in the corner, made big at 4:43:09 to pick a game, given up 33 s later.
- **Cause:** no USB mouse is plugged into Karaoke Go (the new PC, since Dec 23), and Windows draws no pointer at
  all when no mouse is attached. The pad still moves the pointer and clicks. Same as Dec 17, which was answered with
  "keep a USB mouse plugged in" (he turned down Windows' Mouse Keys). Not a fault of 179-183: the pad was checked
  on the bar PC on 183 (pointer 960,540 -> 1020,580 -> back).
- **Fix (barkaoke.py, `pointer_loop` / `POINTER` / `pointer_wake` / `pointer_view`):** a thread started with the
  player makes two small plain popup windows (class background brush + Windows' own `DefWindowProc`, no drawing
  code), cut to an arrow with `SetWindowRgn`: a black one and a smaller white one on it. Topmost, tool window,
  `WS_EX_NOACTIVATE` (never takes the keyboard from the game or the TV page). Every 30 ms while awake they are put
  ONE PIXEL down-right of the real pointer (`GetCursorInfo`), so a click always lands on what is under the pointer,
  never on the arrow. Size = screen height / 36 (60 px on the 4K TV).
- **When it shows:** `pointer_wake()` is called by every pad move / click / scroll (`remote_input`, 15 s) and when
  the game is made big (`corner_place(activate=True)`, 25 s). At home it shows only if Windows shows no pointer of
  its own (`CURSORINFO.flags` without CURSOR_SHOWING, or `SM_MOUSEPRESENT` = 0). On a travelling player it shows
  whenever awake: whether Windows admits to showing none on a mouse-less PC could not be checked from afar, and two
  arrows side by side on a night it has a mouse is the smaller harm. Setting `own_pointer`: false = never,
  "always" = as a traveller. `/api/input {"pointer": "show"}` forces it for 15 s (to look at it on a PC with a mouse).
- **Readable from afar:** `/api/input`'s answer and the traveller's report have `pointer`: `ours` (ready / failed:
  why), `windows_shows_one`, `windows_says_mouse`, `ours_on_screen`.
- No Windows setting is changed.
- Tested (sandbox, a stand-in for user32/gdi32): the windows are made with the right styles and arrow shapes, and
  the show / hide rule in 8 cases.
- **On the bar PC for real (184, 4:55 pm):** `/api/input {"pointer": "show"}` then a move: `ours` "ready",
  `ours_on_screen` true, and the screenshot (`/api/corner/shot`) shows a white arrow with a black edge exactly at the
  pointer (1160,660), over the karaoke page. Hidden again 15 s after the last pad use. Pointer put back at 960,540.
- **Karaoke Go, read from the bar PC at 4:55 pm, on 184:** `pointer` = `ours` "ready", **`windows_shows_one` false**
  (Windows itself says it is showing no pointer: the diagnosis, from the PC), `windows_says_mouse` true (so that
  one can't be trusted: it says "mouse" with none plugged in), size 60. Not yet seen in use there.
- The bar PC also reports `windows_shows_one` false (over the karaoke page), so at home the arrow shows with the pad
  as well.
- Seen in both screenshots, and in the 1:28 am one before any of this: the Windows taskbar is showing over the
  bottom of the bar PC's karaoke page, with the Start button outlined (the taskbar has the keyboard). It was there
  with the arrow hidden too, so it is not the arrow. Most likely the Claude desktop app on that PC taking the front
  while the chat uses its browser. Not looked into, nothing changed.

## v183 (Dec 31, 9:45 am) -- no player change: the PCs' copies of the app get the 🔄 Update button

Andrew, 9:17 am: "Add update button to admin tab". Done in bar-ticker (index.html + ticker.py, its HANDOFF Dec 31):
a 🔄 Update button beside the health line on the PC's own admin page. It uses the player's existing
`/api/update_now` (`update_now()`: leaves `update-now.txt`, tries `schtasks /Run /TN "Karaoke PC sync"`). This bump
only makes apply.ps1 download the new pages. **Not known:** whether the player is allowed to start that task on
the real PCs; if not, the update still comes at the next 15-minute check and the page says so.

**Karaoke Go's game, read from the bar PC at 9:22 am** (Andrew, 9:16: "I just turned on off the game on corner"):
```
09:14:56 asked from the app: on=True
09:14:56 opening tv.youtube.com, tl l, muted
09:14:59 window on screen 2 s after opening, showing "tv.youtube.com_/live"; picture 1612x906 at 57,57
         on a 3840x2160 screen (Windows scale 300%, at sign-in 300%)
09:15:01 asked from the app: on=False   (three times)
```
The picture was the right size for Large (42% of the TV's width) on the real 3840x2160. **But "at sign-in 300%"**:
the PC has been restarted with the TV on since the night (at 1:26 am its screen read 1280x720, i.e. sign-in scale
100%). So the fault's condition was gone by then, and this does not show the v179 fix working; it shows the
window is right when the PC starts with the TV on, as on Dec 25. The fix is proven only by a start with the TV
off: then the history line will say "at sign-in 100%" with a right-sized picture. He did not try Make it big.

## v182 (Dec 31, 9:25 am) -- ...and "turned on" means the On button, not a change of service or link

Told that v181 re-read the TV's size on the On button, on picking a service and on opening a link, Andrew answered
(9:14 am): **"On button"**. Read as: only turning the game on should re-read. (Karaoke Go's game history was empty
at 9:14, so it was not "I pressed the On button".)
- `corner_set`: `CORNER_SCR` is cleared (so the next placing reads the screen) when the game goes from off to on
  (the On button, or a service / link picked while it was off: that turns it on), or when the On button is pressed
  while it is on (`on` without `site` or `url`). Not when the service or link is changed with the game already on.
- `corner_open` no longer re-reads: it reads only if there is no size yet (the player just started with the game
  on). A window that died and is reopened keeps its size.
- Tested (sandbox, stand-in for user32): 12 steps, each re-read / kept as above. Then on the bar PC: see below.

## v181 (Dec 31, 9:10 am) -- the game window reads the TV's size only when it is turned on

Andrew, 8:45 am: "Couldn't it read the tv size when I click game on corner on then off?" and, told that it already
read it on every look, 9:02 am: **"I think it should only check size when I turn it on and by turning it off and on
again will check to see if anything changed"**. His rule, done as asked.

- `CORNER_SCR` / `corner_laid_for()`: the screen size the game window is LAID OUT for. Read (a) every time the
  window is opened (`corner_open`: On from off, a site, a link, reopened after it died, the player starting with
  the game on) and (b) on any "on" from the app even when the window is already open. Kept otherwise.
  `corner_rect()` uses it. Before, `corner_rect()` read the screen on every look (every 2 s).
- Not layout, so still the size right now (`corner_screen()`): the pointer's limits (`remote_input`), the phone
  pad's scale (`/api/corner` "screen"), where the TV page moves its cards (`corner_tv`).
- When the two differ while the game is on, the app's game card says so (`corner_size_note()`, sent as the view's
  `msg` when there is no other message: "⚠️ The TV's size changed since the game was turned on (3840x2160 then,
  1024x768 now). Turn the game off and on again."), and the history gets one line. `/api/corner` has `laid_for`;
  `win` and the traveller's report have it too.
- **What this changes in practice (told to Andrew):** a TV that goes off and comes back no longer disturbs the game
  (it keeps the layout it had). But a PC that starts with the game ON and the TV OFF lays the game out for
  Windows' no-TV size (1024x768): when the TV comes on the game is small until he turns it off and on. Before
  v181 that case corrected itself within 2 seconds.
- Tested (sandbox, a stand-in for user32 whose screen size can be changed): read at turn-on; kept through TV off /
  TV back / a change to 1080p, also when made big; re-read by off-then-on and by picking a site; "big" alone does
  not re-read; the app's line appears and clears; the history line (once per change).
- The v179 fix (real pixels) is still **not confirmed on Karaoke Go**: its game history was empty at 9:00 am.

## v180 (Dec 31, 8:50 am) -- no code change here: the bar PC's copy of the app is refreshed (music choice no longer expires)

Andrew said "Yes" at 8:43 am to both things asked at the end of the night's work:
- **The bar PC is back on No music** (8:44 am, through its own copy of the app at localhost:8080: `mode off`,
  `pc_jukebox off`, `pc_quiet`). The open mic had played from about 1:45 am to 8:44 am. Nothing playing 30 s later.
- **bar-ticker's fix is pushed** (`standin_mode_load()` has no 24 h limit any more; bar-ticker/HANDOFF.md, Dec 31).
  This bump only makes apply.ps1 download the new ticker.py for the stand-in. The No music set at 8:44 am is kept
  over this restart either way (it is minutes old).
- Karaoke Go at 8:44 am: on 179, game off, **its game history is empty: he has not tried the game since the fix.**
  The 179 fix is still unconfirmed on the PC that had the fault.

## v179 (Dec 31, 2:05 am) -- Karaoke Go's game window "super small" and "won't go center screen": real pixels on every thread

Andrew, 1:35 am (answering what he meant by "game on screen not working"): "It was supper small and karaoke go
won't go center screen".

**The likely cause (NOT seen on the PC: worked out from what it reported, and from the code):**
- Karaoke Go's player reported its screen as **1280x720** at 1:26 am. On Dec 25, on the same 4K TV, it read
  3840x2160. Exactly a third. Its graphics line, read once when the player starts, said **1024x768**: Windows had
  signed in with the TV off (or on another input), at 100% scale. Then the 4K TV came on at 300%.
- `win_api()` asked for `SetProcessDPIAware()` only. That ties a program to the scale Windows had at sign-in. With
  the real scale now three times that, Windows hands such a program every size and position divided by 3 and
  multiplies what it sends back: `GetSystemMetrics`, `GetWindowRect`, `SetWindowPos`. So placing still worked.
- But `corner_place` then cuts the window to its picture with `SetWindowRgn`, and a region is not rescaled. The cut
  was worked out in the divided numbers and applied in real pixels: the game window was cut to a third of its
  width and height, from its top left corner. In the corner: a tiny picture. Made big: a tiny piece at the upper
  left of where the big window sits, so it never looked centred. That is both things he said.
- Why not before: the player had always been started with the TV already on, so sign-in scale = real scale.

**The fix (barkaoke.py, `win_api()`):** the player now asks for per-monitor sizes, which have no memory of sign-in:
`SetProcessDpiAwarenessContext(-4)` once (per-monitor v2 for the whole player), the old call kept as a fallback, and
`SetThreadDpiAwarenessContext(-4, else -3)` on EVERY call of `win_api()`, so each thread that touches windows, the
pointer or the screen (corner_loop, corner_apply, the web threads behind the pad and the screenshot) works in the
screen's own pixels even if the player-wide call was refused. Every user of those APIs goes through `win_api()`
first (checked: remote_input, type_text, corner_shot, to_front, kiosk_window, corner_*). On a PC whose scale was
already right (the bar PC) the numbers are the same as before.

**So it can be read from afar next time:** `CORNER_WIN` (and so `/api/corner` "win") has `screen`, `dpi`
`[at sign-in, the game window's]` (96 = 100%) and `px` (what the two calls answered); the traveller's report has
those plus `pic`, `want`, `win`, `fit`; the history's "window on screen" line now ends with e.g.
`picture 1612x907 at 57,57 on a 3840x2160 screen (Windows scale 300%, at sign-in 100%)`.

**Tested (sandbox, no Windows here):** `win_api()` run against a stand-in for user32: the calls made and their
order in four cases (normal; player-wide call refused; v2 refused on the thread so v1 is taken; an old Windows with
none of the new calls), and that every later `win_api()` call sets the thread again. The history line with sizes.
**Then tested on the bar PC on 179 (1:54 am, real Windows, 150% scale):** `px` = "player: real pixels", "thread: real
pixels" (both calls took); game on: window found, above, picture exactly where wanted (480x270 at 28,782 of
1920x1080); made big: 1344x756 at 288,162, exactly centred; the history lines were written. Put back to off / Prime /
bottom left / small. So the new calls work on Windows and nothing changed where the scale was already right.
**NOT tested: on Karaoke Go, the PC that had the fault.** Whether a region really is left unscaled is from how the
symptom fits, not from a test. **To confirm:** Andrew turns the game on at Karaoke Go; then bar PC `/api/info` ->
`traveller_last.diag.corner`: `screen` should read 3840x2160 (not 1280x720), `px` "real pixels", and `pic` about
42% of the screen's width for Large. If `screen` still reads 1280x720 the TV really is in that mode and the cause
is something else.

**If it is still wrong after 179:** restarting Karaoke Go with the TV already on and on the PC's input puts it back
in the Dec 25 state (sign-in scale = real scale), where the game window was fine.

**Side effect found at 1:52 am, NOT put right:** the bar PC had been quiet at 1:27 am (idle screen, no song, open mic
switched on, so its stand-in was on No music or Jukebox). Installing 178 restarted the stand-in and it came back
on karaoke: the open mic has been playing in the basement since about 1:45 am. Cause: bar-ticker's
`standin_mode_load()` drops a kept choice older than 24 h, and the ticker has been off since Dec 29. Turning it back
to No music from the chat was refused at the time (it changes what plays in his house without his say). **Done at
8:44 am after he said yes, and the fix pushed: see v180 above.**

**Still open from this report:** on Dec 25 he also wrote "Netflix is not inlargering in the center" (the screen read
3840x2160 then, so that was not this); it was never followed up once Netflix loaded.

## v178 (Dec 31, 1:45 am) -- the game window keeps a history; home keeps Karaoke Go's last report

Andrew, Dec 31 12:07 am: "Karaoke go game on screen not working". Nothing more said at that point. This version only
makes the next try readable; **the likely cause and the fix are in v179 above** (he answered at 1:35 am).

**What was looked at (1:26 am; the one look at Karaoke Go took 78 minutes to be approved):**
- Karaoke Go: version 177, on "Foster Cottage" Wi-Fi (signal 78), home reachable, 4.3 GB memory free, open mic
  playing. Game: OFF, YouTube TV, top left, Large, muted, no window, **no message**. So by then he had turned it off
  (or never got it on) and the PC had nothing to say about the try. Its log can't be read from afar.
- Bar PC, same version, same code: turned the game on with YouTube TV at 1:27 am: window found in 12 s, title
  "Live - YouTube TV", above the karaoke page, seen in a screenshot. Put back as it was (off, Prime, bottom left,
  small). So the game window code works on 177; what failed is Karaoke Go's own (its sign-in, YouTube TV away from
  home, its TV, its Edge), or something about how he used it.
- Nothing in 175-177 touches the game window. v176 re-downloaded the phone pages to Karaoke Go; the corner card's
  code in index.html is unchanged and the traveller-only parts were read again: nothing found.
- The game can't be turned on at Karaoke Go from here (POST /api/corner is this-PC-only there, behind the admin PIN).
- Seen again on the bar PC: the Windows taskbar shows over the bottom of the screen while the game window is open,
  and with the game bottom-left it covers the lower part of the picture. Still not looked into.

**The change (barkaoke.py):**
- `CORNER_HIST` / `corner_note()` / `corner_watch()`: up to 40 plain lines, day and time first, kept in
  `player\corner-history.json`: "asked from the app: on=True, site=yttv", "opening tv.youtube.com, tl l, muted",
  'window on screen 6 s after opening, showing "..."' (", but BEHIND the karaoke page"), 'now showing "..."' (the
  window's title: a sign-in or "verify your location" page shows up here), "the window is BEHIND the karaoke page",
  "the window closed by itself N s after it opened (the browser ended with ...)", "no window on screen 20 s after
  opening (...)", "message: ...". Each kind is held back so a flickering window can't push the rest out.
  `corner_watch()` runs first inside corner_loop's lock, so a window that died is seen before it is reopened and a
  window being replaced is never read half-way. Turning it off from the app is not "closed by itself".
- `/api/corner` has `history`. A traveller's report home (`travel_diag`) has the last 20 lines plus `open`, `above`,
  `msg`, `spot`, `size`, `link`.
- At home `/api/info` has **`traveller_last`**: `{who, at, diag}`, the traveller's last report, kept after it goes
  quiet or is switched off and over a restart here (`player\traveller-last.json`). `traveller_diag` is still only
  there while it is calling. **So: read `http://localhost:5555/api/info` on the bar PC (no approval needed) and look
  at `traveller_last.diag.corner.history` to see what Karaoke Go's game did, even hours later.**

**Tested (sandbox):** the watch with made-up window states (found, title held back then written, behind once a
minute, closed by itself with the browser's code, no window after 20 s once, message once, off from the app, a
link, 100 extra lines stay at 40); two real players, one set as a traveller of the other: its history showed at
home live, stayed as `traveller_last` 34 s after the traveller was stopped, and was still there after home was
restarted. **Not tested:** on Windows with a real game window (the lines come from the same `CORNER_WIN` the app
already shows).

**Asked Andrew:** what he sees when he turns it on, and which service.

## v177 (Dec 30, 10:50 am) -- the TV's QR code follows the network (Karaoke Go starting with no Wi-Fi)

Andrew, 10:02 am: "if it loses or doesnt have internet at the start. if need the update the QR code onces it does",
then "Karaoke go is probably more pron to this". Shown the finding and the test, he said "yes" to sending it (10:41 am).

**Why it didn't:** tv.html asked `/api/qr` once when the page loaded and then every 5 minutes. With no address at
that moment `guest_qr()` answers `{}` and the page keeps its built-in code, which is the ticker's at home
(`http://192.168.5.0/play`) and leads nowhere at a friend's house. So a Karaoke Go that started before it had Wi-Fi
kept that code for up to 5 minutes after joining the hotspot, and then kept the hotspot's code for up to 5 minutes
after being moved to the house's Wi-Fi from the 📶 card.

**The change (tv.html only; barkaoke.py is the same file as in 176, so `/api/info` `code` does not change):**
- `/api/qr` is asked every 10 s (`cache: "no-store"`) and drawn only when it differs from the code on screen (`shown`).
- `copies()`: the open mic's small "your song next" code (`#qr2`, until now copied once when its card appeared) and
  the trivia join picture (`#tqr`) are redrawn with it.
- No address (an empty answer) still leaves the last code up, as before.

**Tested here** with `tools/qr-test/` (new: the real player with its address read from a file, the real tv.html in
Chrome, every code read back with a QR reader): no network at start -> the built-in code; hotspot address appears
-> right code after 7.6 s, also read off a picture of the whole 1920x1080 screen; address changes to the house's
-> 9.0 s; network gone -> the last code stays; back on a third network -> 4.6 s, and the open mic copy and the
trivia picture show the same new code; nothing is redrawn while the address is the same (0 drawing calls in 25 s);
no page errors. Version 176's files fail the same run from the second step on (the TV keeps the built-in code).

**NOT tested:** Windows, Karaoke Go itself, a real move from the hotspot to a house's Wi-Fi. The open mic was faked
in the browser and the trivia picture was added by the test (see the README there).

**Left as it was:** with no network at all the TV still shows the home ticker's code beside the red "No Wi-Fi here
yet" box. Nothing can be scanned then anyway; Andrew asked for the update once there is a network, not for hiding it.

**To confirm on Karaoke Go:** start it with no known Wi-Fi in reach, turn the iPhone hotspot on: once it has joined,
the code on the TV should change within about 10 s. `http://<its address>:5555/api/qr` -> `url` is what the code says.

**Also asked, 10:06 am: "why is usb sound a thing?"** Told: the app's Sound card lists every output Windows reports
as plugged in, and `audio_kind()` calls one "usb" when Windows' name for it has "USB" in it (a USB sound box such as
his Behringer UFO202, some mic boxes). Which device it is on his PC is NOT known: he was asked for the name on the card.

## v176 (Dec 29, 3:10 pm) -- the app at ONE address that follows the ticker on and off; music tiles on the PC's copy

Andrew, 2:38 pm, the ticker off: "Bar ticker is down or off but want to use the same app to use the music or
Karaoke, cant we have it wait for 60 then switch to Karaoke PC version". Then: "That works but I am using the ipad
look", "need more Access for when ticker is down for Karaoke or jukebox control or no music", "So if Bar ticker
turn back on will it switch over", "will it switch if bar ticker goes down?".

**Why his icon couldn't switch:** it was saved from the ticker's own address (192.168.5.0). With the ticker off
nothing answers there, so no page loads at all. The PC had already taken over correctly (stand-in on :8080, front
door on :80); he just had no icon that led to it. And the front door answered "/" with a redirect, so an icon saved
from it was an icon for whichever side it redirected to that day. It also dropped "/ipad" (sent it to "/").

**The front door now carries the app (barkaoke.py, `Front` on port 80, home PCs only):**
- `http://192.168.4.100/` (phone) and `http://192.168.4.100/ipad` (iPad look) ARE the app: every request except the
  guests' `/play` is passed through (`front_pass`) to the ticker when `STANDIN["up"]`, else to this PC's copy on
  `127.0.0.1:STANDIN_PORT`, else a waiting page (503 JSON for the app's own calls). GET/POST/PUT/DELETE/HEAD, bodies
  streamed (pictures and videos for the ticker), cookies and Range passed on, Location kept at the front door's
  address. 4 s to connect, 120 s for the answer (the app's slowest call is 90 s).
- Pages get `FRONT_WATCH` added before `</body>` (ES5, for the iPad mini 2): it asks `/front/where` every 5 s and
  reloads when the side changes, with a blue line across the top meanwhile. Sides: "ticker", "pc", "wait" (the ticker
  missed 2 checks or just refused a request, or this PC's copy isn't up yet).
- Timing is standin_loop's, unchanged: off after 3 missed checks (~45 s) then the copy starts = his "wait for 60";
  back after 2 good checks (~30 s).
- Guests' `/play` keeps its redirect (the TV's code): nothing changes for guests. A travelling player (HOME set)
  keeps the redirect for everything: Karaoke Go has no ticker to follow, and its admin PIN counts wrong tries per
  phone address, which a pass-through would turn into one address. The redirect now keeps `/ipad` and `/ipad-play`
  and a short query (`/play?admin=1`).
- Only callers on the home network / Tailscale / this PC (`lan_caller`). The upstream is never chosen by the caller.
- Settings: `front_pass` (false = the old redirects), `ticker_port` (testing only).
- `standin_loop` deletes `standin\standin-mode.json` when the ticker is back (see below).

**Music tiles on the PC's copy (bar-ticker change, reaches the PC with this version):** Karaoke on the TV, Jukebox
on the PC, No music, done by the PC itself. Full notes in bar-ticker/HANDOFF.md, Dec 29. No Spotify connection and
no Fire TV switch exist on a stand-in: Spotify's app is opened / muted (`jukebox_pc`), the TV's input is his remote.

**Tested (sandbox):** real barkaoke.py with a pretend "is the ticker there" answer, the real app in --sim mode as
the ticker, the real stand-in started by standin_loop:
- ticker on: `/` and `/ipad` through the front door are the ticker's pages (byte-identical plus the added lines), a
  setting saved through it reads back, a 3 MB upload arrives whole, `/play` redirects as before.
- ticker off: side ticker -> wait -> pc in 42 s; back on: pc -> ticker in 29 s; the stand-in killed (as an update
  does): back in 15 s with "No music" still set; ticker back: the kept file is gone, the stand-in stopped.
- Chrome, iPad size, page left open: it reloaded onto the ticker 24 s after the ticker came on, and onto the PC's
  copy 45 s after it went off, the blue line showing each time. No page errors.
- Dead ticker address: waiting page for pages, 503 JSON for calls.
**Not tested:** on the real PC (the ticker really was off at the time, so only the stand-in side can be seen there
until it is on again), on the real iPad mini 2 (the added script parses as ES5), as a Home Screen app on iOS.

**Andrew has to do once:** save the app from the PC's address (phone: http://192.168.4.100/ ; iPad:
http://192.168.4.100/ipad), Add to Home Screen. The old icon (the ticker's own address) still works only while the
ticker is on. The new one needs the karaoke PC on.

**Known gaps:** after a player restart with the ticker off, the app waits ~45 s (STANDIN starts as "up"). The
stand-in starts as karaoke whatever the ticker was last on (unless a choice was made on the stand-in). With the
ticker off the TV's input can't be switched from the app (adb is on the Pi); the PC could do it if Andrew wants
(platform-tools on the PC + one "Always allow" on the TV): not done, not asked.

## v175 (Dec 25, 8:35 pm) -- a song starting over at its end ("it just repeats"); line.json moved
Andrew (Karaoke Go, 8:01 / 8:17 pm): "House music repeats itself", "If I play a song from admin it just repeats..
check everything". ("House" = the name the admin app gives a song he adds himself.)
WHAT WAS CHECKED: Karaoke Go's update log (one apply at 6:56 pm, "who's next is kept (2 song(s))", no repeated
applies); its line and player over 36 s (guests' songs moving on normally, player not restarting: seq climbing);
the stand-in's play list for tonight (every song counted once: a back-to-back repeat doesn't show there); the admin
page (one click handler, no doubled taps); the ticker's add path (one /api/add). Seen at 7:38 pm: House's "Holy
Smokes" in phase "play" at pos 0 while the next song's "starts in" said 8 s = it had just reached its end and
started over.
CAUSE (found by reading tv.html; not watched happening): tick() built its report, and when the answer came back it
wiped `ended` whether or not that report had carried it. A video that ended while a report was on its way lost its
"ended" for good, and the same answer (still that song, cur now null) loaded the song again from 0. The window is
one report's round trip out of every 500 ms: rare on a quick PC, often on a busy one (Karaoke Go since 7:18 pm runs
Netflix in the corner without the graphics chip, on a 4K screen). Old bug, not from today's changes.
FIX: tv.html tick(): one report at a time (4 s abort), and only what the report carried is crossed off (ended /
error / seeked). barkaoke.py /api/player: safety net -- the page reported the last 2 s of a song and is now in its
first 5 with no seek asked and no restart in the last 15 s = the song is over (advance; logged "the TV started ...
over at its end"). control("restart") stamps restart_at so a real restart isn't taken for that.
ALSO: v174 kept line.json in C:\ProgramData\karaoke, where the player (runs as the user) can't replace a file
apply.ps1 (SYSTEM) made -- on Karaoke Go the line was restored once at 6:56 pm and very likely never saved again.
Now it lives in the player's folder (...\karaoke\player\line.json, Users have Modify there); apply.ps1 writes it
there and removes the old one.
TESTED HERE on the real barkaoke.py (Linux, fake songs): two songs added -> line.json right; TV reports to 59.6 of
60 s then 0.3 with no "ended" -> next song, logged; normal "ended" -> next; kill + start -> "who's next is back
after the restart"; a 50-minute-old line is not put back. tv.html parses; apply.ps1 parses. NOT yet seen on a PC.
STILL OPEN from 7:36 pm ("Nothing should be ready until words and if time review songs like holy smokes if it has
time"): asked Andrew what was wrong with Holy Smokes (home has it voice-timed, grade B; it is a "(Lyric Video)" so
the TV shows no words of ours over it). The review in spare time exists (tonight at home: 9 looked at, 8 better;
178 on the fixable list) but only runs when NOTHING plays, and at home the open mic plays all night with the
ticker left on karaoke. Idea, not built: let the fast voice timing work through failing songs while only the open
mic is on (wordfinder fast_one, rank 3, two threads).

## Dec 25, 7:20 pm -- Netflix in the corner WORKS on Karaoke Go (Andrew: "That worked for Netflix")
Karaoke Go on 174, game window on Netflix, soft (graphics acceleration off) = true, one sound session from the
window (so video is playing; muted as set). Its report: Intel HD Graphics 530, driver 31.0.101.2114 (Aug 2022, a
real Intel driver, not Windows' basic one), 3840x2160, Edge 159.0.4402.78, Widevine present (Edge's and the corner
profile's). Two things changed together in 172/173 (light flags off the game window on an 8 GB PC; --disable-gpu for
Netflix), so WHICH one cured it is not known. To find out when the PC is home: config "corner_soft": [] (GPU back on
for Netflix) and see whether it still loads. Left as it is: it works.
Also: "Ordinary" (Live at Lollapalooza) got its words on the bar PC after 174 (49 lines, 'Ordinary' by Alex
Warren/Luke Combs; quick check "unclear", len_diff 69 s, grade C, on the fixable list for voice timing).

## v174 (Dec 25, 6:45 pm) -- words for live / shared-credit songs; who's next survives an update
1. NO WORDS (Karaoke Go, Drew's pick): 'Luke Combs & Alex Warren - Ordinary (Live at Lollapalooza)' played with no
   words. The song DID wait: home's word finder had finished in 9 s with status "none" (grade words F, text null) --
   the lyrics site was asked for track 'Ordinary (Live at Lollapalooza)' by 'Luke Combs & Alex Warren' and has
   nothing under that; with no lyric text there is nothing for the voice timing ("take the music out, line the words
   up with the singer") to line up. Checked on lrclib.net from the bar PC's browser: 'Ordinary' + the same artists
   (or either one alone) returns the live single ('Ordinary - Live from Lollapalooza', 205 s, timed).
   wordfinder.py: loose_names() (LIVE_TAG / LIVE_TAIL strip '(Live at ...)', '(Acoustic Version)', '- Live';
   ARTIST_SPLIT tries each artist of a shared credit), used in candidates() ONLY when the usual lookups found nothing,
   and the record's artist must contain one of the asked artists. NAMES_V 1 -> 2 and names_differ() counts
   loose_names, so songs cached as "none" get one more look. The words come from HOME: Karaoke Go needs no update
   for this, the bar PC does.
2. WHO'S NEXT: Andrew asked "If I update will it keep who's next". It did not (the line was memory only; the Update
   Karaoke button / a restart emptied it; the automatic check already waits while a guest's song plays or waits).
   Now: barkaoke.py line_keeper() writes C:\ProgramData\karaoke\line.json when the line changes (+ once a minute) and
   line_restore() puts it back through add() at start if under 45 min old (the song that was playing goes back to
   the front and starts over; open-mic songs aren't kept). apply.ps1 writes the same file from /api/state just
   before it stops the player, so updating FROM 173 or older keeps the line too. Tested here: the apply.ps1 part
   in PowerShell 7 against a mock player (3 songs, 1 song, none; non-ASCII title), apply.ps1 parses, restore logic
   with fresh / stale / single / broken files. NOT yet seen on a real PC. A plain Windows restart on a version
   before 174 still loses the line (nothing writes the file).

## v173 (Dec 25, 6:00 pm) -- Karaoke Go's game window opens like the bar PC's (no slimming on an 8 GB PC)
Andrew: "Didn't try to play anything" = Netflix shows its red loading circle before he can pick a show (so not only
a playback / copy-protection matter; v172's reasoning is weaker than written there, its change stays).
TEST ON THE BAR PC (5:55 pm, about a minute, then put back to off / Prime / small; pointer back to the middle):
game window on Netflix -> "Who's watching?" loads; clicked the first profile -> title "Home - Netflix". Nothing
played. So the window itself (frame removal, cut, on top, app mode) is fine with Netflix; the trouble is Karaoke Go's.
Differences left: LIGHT_EDGE flags, that PC's graphics, its Netflix sign-in, the cottage's internet.
- small_pc() (< 6 GB, psutil): the corner browser gets the LIGHT_EDGE flags only on a small traveller (the old Atom).
  The TV kiosk still gets them on any traveller (works, left alone). corner view shows "light".
- Still from v172: Netflix on a traveller opens with --disable-gpu; gfx report.
- Karaoke Go was still on 171 at 5:52 pm; it goes straight to 173.
- Tell-tale to read from afar: corner title "Netflix" = picker / loader, "Home - Netflix" = loaded.
- Seen in passing on the bar PC: Windows' taskbar lay over the bottom of the screen while the game window was open
  (gone again after the game was turned off). Not looked into.

## v172 (Dec 25, 5:50 pm) -- Netflix in the corner on Karaoke Go: opens with graphics acceleration off
v171 didn't help: Andrew's photo (TV on v171) shows the corner window in place, navy, with Netflix's red loading
circle and nothing else; no sound session from the corner; title "Netflix". Likely cause (NOT confirmed): Edge plays
Netflix through PlayReady on the graphics chip, and that path hangs on this new PC (a known Edge + Netflix trouble with
a spinner and no error code; the usual cure is "Use graphics acceleration when available" off). corner_soft(): for the
sites in config "corner_soft" (host fragments; default ["netflix.com"] on a traveller, [] on the bar PC) the corner
browser gets --disable-gpu, so Edge falls back to Widevine in software. Changing the site reopens the window, so
YouTube TV etc. keep the GPU. Also gfx_look(): once, 60 s after start, graphics card + driver + Edge version +
whether WidevineCdm exists (Edge's folder and corner-browser's) -> /api/info "gfx" and traveller_diag "gfx";
corner view/diag show "soft". If Netflix still spins: read gfx (basic display driver? no Widevine?), ask Andrew to
try netflix.com in ordinary Edge on that PC, and consider the same for Prime (also PlayReady in Edge).

## v171 (Dec 25) -- Netflix wouldn't load in the corner on Karaoke Go
Likely cause: on a traveller the corner browser got all of LIGHT_EDGE, including --disable-component-update and
--disable-background-networking; the DRM pieces (Widevine CDM / PlayReady support) come as Edge components, so a
fresh corner-browser profile never got them. corner_open now drops those two flags (the TV kiosk keeps LIGHT_EDGE).
Not confirmed live (Karaoke Go was off-line from home when reported). First Netflix load after this may take a minute
while Edge fetches the component.

## v170 (Dec 25) -- bump only: stand-in gets the Top 10 that ranks by picks with no counts (bar-ticker change)

## v169 (Dec 25) -- bump only: Karaoke Go's stand-in gets the Top 10 counting fix
No PC code change. apply.ps1 re-copies the stand-in's ticker.py from bar-ticker, which now counts plays even with
no LED words (Karaoke Go's Top 10 and More faves never filled before). Songs count from now on; earlier ones are lost.

## v168 (Dec 24) -- a song waits for its words, no "starts anyway"
Andrew: "On karaoke the song can't start until the words are done" and picked "keep waiting for words" (not start
sooner). words_wait 120 -> 900 and fix_wait 420 -> 900 (safety nets only; words_pending() already lets a song go at
once if the word finder stops answering). TV intro card: "It starts as soon as the words are ready" instead of the
"Starts by itself in m:ss either way" clock. The open mic keeps playing while a guest's song waits, as before.

## v167 (Dec 24) -- music videos behind trivia on the TV
Andrew: "On trivia, option play video on the background". OM["trivia_video"] (saved in open_mic.json, set through
/api/open_mic, shown in om_view). trivia_watch() polls game_view() every 2 s into TRIV["on"]; trivia_bg() = option on
and a game showing. Watchdog: the open mic plays when trivia_bg() even with the open mic off or no ticker_asked, gap
cut to 5 s. tv_state: trivia_bg when the playing song is an open-mic one. tv.html: trivia shows over the playing
video (body.trivia-bg: translucent panel; words, song card, open-mic card hidden), video at 40% volume. A guest's
song still takes the whole TV (trivia hides as before).

## v166 (Dec 23) -- open-mic stock: don't keep an empty list for an hour
Right after the bar PC restarted for 165, its word checks weren't loaded yet, so /api/remote/openmic answered [] and
Karaoke Go cached that for an hour. travel_stock now forgets an empty answer and asks again next round (20 s).
Checked live: home's list has 3,086 songs once its word finder answers.

## v165 (Dec 23, noon) -- open mic on Karaoke Go
New Karaoke Go (8 GB, 449 GB free on C:, travel ok, 0 songs) had no open mic: open_mic_pick only took videos with
WORDS_OK==1 on the PC itself, and a traveller has no word finder and started empty. Now:
- home: GET /api/remote/openmic = open_mic_list() (words-checked sing-alongs, one upload per song, artist first).
- traveller: travel_stock() thread copies a stock of those (OM_STOCK = open_mic_stock, 150) 3 at a time as low jobs;
  open_mic_pick also accepts home's okmap (TRAVEL["okmap"]) as "words checked". Open mic should start a few minutes
  after the update. Both PCs need 165 (home serves the list).

## Dec 23 -- new Karaoke Go PC (Windows 11 25H2), replacing the Atom
Andrew got a new PC for Karaoke Go; Tailscale already on it (shows as "karaokego", 100.64.147.108), old karaoke-go
removed from Tailscale. setup-travel.ps1 now renames the PC to karaoke-go whatever it's called (was: only if "karaoke"),
so setup-windows.ps1 + setup-travel.ps1 can run back to back in one window with one restart. Still to do by Andrew
at the PC: run the combined line, restart, auto-login (netplwiz), Disable key expiry for karaoke-go, songs card/drive,
TV resolution. Specs unknown yet: if >= 6 GB, apply.ps1 already keeps the full tools (only $small / $travel trim).

## v164 (Dec 18, 3:55 pm) -- song name shows the artist for song-only titles
Andrew's photo: open mic showed just "No Vacancy" (upload titled "No Vacancy" on "Treaty Oak Revival - Topic").
song_with_artist(title, channel) adds the artist from the channel (drops " - Topic", "VEVO", splits "BaileyZimmerman")
when song_name() has no "Artist - Song" dash; skips karaoke/lyric channels. Used for the entry's "song" (new_entry, swaps)
and search rows. song_name()/song_key() unchanged (keys and doubles grouping stay the same).

## v163 (Dec 17, 1:50 am) -- retired copies deleted after a month (Andrew's OK)
retired_clean() runs every 10 min: songs\retired\_when.json records when each file arrived (os.replace keeps the old
file date, so mtime can't be used); anything there over RETIRED_DAYS (30) is deleted. Files already in retired start
their 30 days on first sight.

## v162 (Dec 17, 1:45 am) -- one copy of each song (Andrew's rule)
Andrew OK'd: clear the extra copies and make it the rule going forward. purge_doubles() runs every 10 min with
scan_library/purge_junk: groups LIB by (kind, song_key = squeezed song_name), only names with "Artist - Song", keeps the
best by keep_score (owner's pick > guest's on-purpose pick > words good > artist/label/VEVO or known karaoke channel >
channel known > rank) and retire()s the rest (moved to songs\retired, not deleted; upload added to _retired so it
isn't fetched again by itself; never the playing/queued copy or a _chosen one). Before: 3,163 karaoke files / 3,053 songs,
2,326 videos / 2,317 songs. Live takes ("(Live ...)") stay separate songs on purpose.

## v161 (Dec 17, 1:40 am) -- TV words follow a swap to another upload
Andrew: after the swap to the good "Nine Ball", the ticker's words were right on but the TV's were way off. tv.html
cached the words by title only, so the same title on a new upload kept the old upload's timing. The ticker already
re-asks when the file changes. Now the TV's words key is title + YouTube id + file, and a late answer for the old one is dropped.

## v160 (Dec 17, 1:35 am) -- open mic plays one upload per song
Andrew: open mic played "Zach Bryan - Nine Ball" from a fan upload (album picture, 170 s vs the record's 191 s, so the
words drifted), and asked "why are we doubling songs?". The PC had several uploads of the same song and open_mic_pick()
chose by YouTube id, so each copy was its own pick. Now: drops somebody-else / concert takes, keeps one upload per song
(owner's pick > trusted channel > has channel info), and counts recent plays by song. Guest "ready" list already did this.

## WHERE THINGS STAND (Dec 13, 1:45 pm) -- read this first
- **THE BASEMENT'S SOUND WIRING IS ABOUT TO CHANGE (the speaker chat, midnight Dec 14 -> 15). No code in this entry; parts are ordered, nothing is rewired yet.** Read with "Version 124" below.
  - **The problem that was left:** hiss ("white noise") in the speakers. Andrew: "If I don't keep the Pyle up some you can['t] hear the mic." The Pyle's MIC input has a noisy booster; the higher its knob, the louder the hiss. He got frustrated ("so frustrated"); he wants "something easy and fun" and the hiss gone. Budget he gave for any new box: $125, small, behind the TV.
  - **What he found himself, 10:36 pm:** "Pc to hdmi to Pyle sounds great." So the Pyle's 3.5 mm input (switch on STEREO) is clean; the mic input is the trouble.
  - **His mics: Bekboes CD-02** (dual UHF handhelds on a charging dock). Back panel, read off his photo: ANT-B, DC-12V, a micro-USB port marked "DC-5V / LINE-OUT", XLR BALANCED-B, a 1/4 inch **MIX-OUT**, XLR BALANCED-A. It came with a cord that is USB on one end and 3.5 mm on the other. **That 3.5 mm end is where he has always plugged the karaoke PC, and the PC's music did come out of MIX-OUT, so on his unit it works as a music INPUT whatever the label says.** A test tonight with that 3.5 mm end in the Pyle gave sound but NO mics. I first told him it was an output (from the label); that was wrong, and he was told so. MIX-OUT is the only jack known to carry the mics. Whether MIX-OUT is strong enough for a line input is NOT known.
  - **Ordered:** (1) a Tisino 1/4 inch TS mono to 3.5 mm TRS stereo cable, 6 ft ("Mono to Stereo Adapter"), for MIX-OUT; (2) a **Cubilux AM-J4** mixer: four 3.5 mm inputs, one output, a knob per input, USB-C powered (about $31). Its listing says it "does not support microphone input" (a bare mic); MIX-OUT is already amplified, so it should be fine, to be heard. Earlier the same day: the Cermant 100 uF non-polarized capacitors for the Polk (see Version 124).
  - **The plan he was given (plan A):** TV headphone jack -> mixer input 1; karaoke PC 3.5 mm jack -> input 2; MIX-OUT (new cord) -> input 3; input 4 turned down; mixer out -> the Pyle's 3.5 mm input, **switch left on STEREO for good, the Pyle's mic input not used.** PC's cable comes out of the mic receiver. In the app the PC's sound stays on the 3.5 mm jack. Knobs set once (tape marks); day to day he uses the TV remote and the app's volume, as now.
  - **His own variant (plan B), also fine:** TV + PC into a mixer, the mixer into the receiver's music input, the receiver blends in the mics, MIX-OUT -> the Pyle's 3.5 mm input. Music comes out mono and passes through the receiver.
  - **First test when the cord arrives, before anything else:** MIX-OUT straight into the Pyle's 3.5 mm input, STEREO, talk into a mic. Clear and loud = done with any mixer. Clear but quiet = the mixer's knob has to lift it; if the Cubilux can't, a Rolls MX44 Pro (up to 30 dB a channel) can. Still hissy = the receiver itself; then the fallback below.
  - **Fallback if his mics don't work out: Rockville RKI65BT** (about $80: two UHF mics, optical / coax / 3.5 mm AUX in, 3.5 mm and 1/4 inch mix out with mics and music blended; its manual doesn't say whether optical and AUX play together). He does not want optical for the TV: the TV remote can't change its volume ("I can't control the tv sound with optical").
  - **Looked at and dropped:** another in-wall amp (the Herdio and StudioFinix wall plates are the same as the Pyle: mic only on the mic setting); USB/PC mics (delay); a balanced 1/4 inch cord (nothing in the chain is balanced except the receiver's XLRs); full-size karaoke amps (17 x 12 inches, over budget); a Fosi BT20A Pro (one input, no mic input); a COOI 2-input mixer with no knobs (he picked the 4-input one instead).
  - **bar-ticker, 8:30 pm (pushed):** the Music tab has "Karaoke PC sound comes out of" (HDMI / 3.5 mm). HDMI only lists once the HDMI sound device is enabled in Windows; he evidently did that to run his HDMI test.
  - **For the next chat:** `tools/tune-test/test_out.py` (the test for that switch) is added with this entry. The sound tune (Version 124) plays 3 dB quieter, which works slightly against the hiss; if he says it got worse, Off (plain) in the card. The guide (`karaoke-pc/GUIDE.md`) still describes the OLD wiring (PC -> receiver -> Pyle mic input): rewrite section 1 "Sound" once the new wiring is in and heard.
- **Version 125 (first chat, 11:05 pm Dec 14): the sound list tells the truth on small PCs.** Karaoke Go (the old Z83-V, Intel Atom) showed one output, "Speakers (Intel SST Audio Device (WDM))", labelled "3.5 mm jack", while its sound went out HDMI. `audio_kind()`: Intel SST / Smart Sound -> "" (no guess); `audio_view()` lists outputs that are ACTIVE or UNPLUGGED, each with `plugged`, plugged ones first (switching still only to plugged ones). App side in bar-ticker (greyed unplugged ones, "nothing to switch" note, one volume slider). Not seen on Karaoke Go yet; whether Windows lists a separate HDMI output there at all is the open question.
- **Version 124 (the speaker chat, a third chat on Andrew's phone, 7:50 pm Dec 14): THE SOUND TUNE, an equalizer on what the PC's player plays, switched ON in the basement with settings worked out for him. Plus the whole story of the static from the front speaker, which is a HARDWARE job he is in the middle of.** Read both halves.
  - **What he asked.** 10 am: a video of the small speaker under the TV, "Why is it doing this when I turn it up"; "It's definitely the front speaker that is tied into the right speaker"; "I just don't want all the static and noise". 7:15 pm: "Would adding a equalizer to the pc that could be adjusted help with all the speakers", then "Can't you do this?", "Can't you ... figure out all the settings", "put everything in the handoff".
  - **The hardware (new facts, nobody had them written down).** Amp: Pyle PWA15BT wall plate (12 V adapter, about 2 A; the maker gives 4 ohms as the lowest load; "100 W" is a peak figure, think 10 W a side). Its input switch reads BT / STEREO / MIC. Speakers: one over the bar each side, plus the new front one under the TV: a **Polk TL1 Center** (two 2.5 inch drivers, 8 ohms, 3 dB down at 125 Hz: it is made to sit behind a receiver that keeps bass away from it). The Polk is **tied in parallel with the right speaker**: a CESS 14 AWG cable with banana plugs goes into a gold binding-post wall plate next to the amp. The TV in the video is an Insignia (Fire TV). Two 8-ohm speakers on the right side = 4 ohms, the amp's limit.
  - **What the video showed** (7 s, the sing-along "Long Live Cowgirls" from the karaoke PC): the song has heavy bass around 52 Hz, and the sound track has short sharp clicks (about a thousandth of a second, all pitches at once) bunched on the loud parts. That is what a speaker or amp hitting its limit on bass looks like. Measured from a phone recording only; nobody has heard it but Andrew.
  - **The diagnosis given.** The Polk gets full-range bass it can't play, so its little cones run out of travel when it's loud. Second: the small amp with two speakers on one side runs out of clean power early. **Not ruled out:** the PC's sound goes headphone jack -> the mic receiver's extra input -> the amp's MIC input, and since 4:25 pm the app's big − / + turns the PC's Windows volume, so "turning it up" may also overdrive that input. The test that separates them: with the Polk unplugged, turn the PC volume right up; if the bar speakers break up too, it is the amp or its input, not the Polk.
  - **The hardware fix, IN PROGRESS.** He pulled the Polk's red banana plug out "until we got a fix" (told: pull the black too or tape the pin, a bare live pin next to the amp's USB port is a risk). He found and was told yes to: **Cermant 10 pcs 100 uF 100 V NON-POLARIZED electrolytic capacitors** ($8.99, Amazon). Turned down first: Rubycon 100 uF 50 V (polarized, wrong for a speaker line) and a 4.7 uF non-polarized (far too small, cuts everything under 4 kHz). **How they go in:** in the Polk's RED wire only (cut it, capacitor between the two ends, lever nuts or butt crimps, tape the legs). One = bass blocked under about 200 Hz. He said "Thinner sound is fine", so the advice was **two end to end** (50 uF, about 400 Hz) from the start. Then: talking-only sound at the old loud setting should be clean; an ear by the right speaker tells whether that one breaks up too (then it's the amp). Offered and NOT wanted: a speaker volume control box, a second small amp ("I just don't want all the static").
  - **The sound tune (what version 124 is).** `tv.html`, "the sound tune": the `<video>`'s sound goes through Web Audio: two high-pass filters (a smooth 24 dB an octave), a bass shelf at 200 Hz, a voice bump at 2.5 kHz, a treble shelf at 6 kHz, then a turn-down (3 dB while the low cut is on, plus the biggest boost, so nothing comes out louder than the file). `barkaoke.py`, "the sound tune": `TUNE` (kept in `<songs>/sound_tune.json`), `TUNE_BAR` = **cut 80 Hz, bass -3 dB, voice 0, treble 0** (the worked-out settings: nothing turned UP, only the rumble a small amp can't use taken out), `tune_now()` rides along in `tv_state()` as `tune`, the TV page answers in its tick with `tune` (on / flat / off / wait / none / err: ...), `/api/audio` GET gives `eq` and POST takes `{"eq": {"on", "cut", "bass", "voice", "treble", "reset"}}`. **Default: ON on a home PC, OFF on a travelling player** (`on = not HOME`): Karaoke Go's speakers are unknown.
  - **Careful by design**, because nobody could try it on the real PC: the video's own sound is not touched until the tune is on AND the browser's sound engine is really running; the filters are joined up before the video is plugged in, and it is wired straight through first; Off = straight through at once, and the page reloads to plain sound when nothing is playing. Sound engine asked for with the roomier "playback" setting (about 0.02 s) so it stays steady while the PC lines up words.
  - **The app** (bar-ticker, same evening): Music tab, under the volume, a fold-down card "🎚️ Sound tune" (On / Off (plain), Bass / Voice / Treble a dB a tap, rumble cut Off/60/80/100/120, "↩️ Back to the settings worked out for the bar"). It goes through the ticker's `pc_audio` action, which now passes `eq`. A PC older than 124 shows "needs the PC's update".
  - **Tested** (tools/tune-test, real Chrome, the real player, a song of four steady tones): the bar tune takes 50 Hz down 22.4 dB, 150 Hz 5.3, 1 kHz and 8 kHz 3.0 (the turn-down); the browser's own figures show no peak; everything at 0 is an exact pass-through; changes mid-song, off mid-song, back on, off + song over (plain page again) all behave; 3.00 s of song in 3.00 s; a browser not allowed to start sound is left alone ("wait") until it is. The app card at phone size: every button, the limits, no script errors. `peaks.py`: why the 3 dB turn-down (the cut can push a loud song's peaks over full level).
  - **NOT tested:** Windows, Edge, the real PC, real music by ear, whether the PC's sound stays glitch-free through the sound engine while the word finder is busy. **If the tune ever makes the sound worse, Off (plain) in the app puts it back as it was**; tell him that first.
  - **What it does NOT cover:** the PC's Spotify app, the TV's own sound (Fire TV apps, the game), Bluetooth straight into the amp, the mics. Covering the PC's Spotify would need a Windows-wide equalizer (Equalizer APO); that changes the sound driver's settings and was left alone on purpose: it can't be tried from here.
  - **First things to find out:** (1) `http://karaoke.local:5555/api/audio` -> `eq.tv` says `on` during a song (or the app card shows "On · set for the bar" with no ⏳); (2) what he hears: it should be a bit quieter and thinner at the same number, and clean further up; (3) whether the capacitors went in and the Polk is plugged back in; (4) the test in "Not ruled out" above.
- **Version 123 (first chat, 12:40 pm Dec 14): the open mic keeps playing until a picked song's WORDS are ready, not just its file.** Andrew picked a new song (Love Story) during the open mic: it switched as soon as the download finished, then sat on "Lining up the words... starts by itself in 1:41 either way". He wants the open mic to carry on until it's fully done, then only the short countdown. `watchdog()`: an open-mic song ends when a queued entry is `ready` AND `not words_pending(e)`, or it has been ready longer than `words_wait` (120 s; then it goes and waits on its card as before), or the ticker went quiet (unchanged). `ready_seen` on the entry marks when the download finished. `tv_state()` adds `words_wait` to the first up-next entry during an open mic; `tv.html`'s banner says "Lining up the words. It switches over as soon as they're ready" (download still says "Getting it ready (N%)"). Tested on a copy (downloading / downloaded + words pending / words ready / over 2 minutes); TV script parse checked.
- **Version 122 (first chat, 12:20 pm Dec 14): open mic keeps its name card up.** Andrew sent a photo of Karaoke Go's TV mid-song: only the "YOUR SONG NEXT" QR showed, and he asked for "the open mic and song name that's on PC karaoke". The card (OPEN MIC pill, "Grab a mic and sing along", the song) already existed on both PCs but, like a guest's card, showed only for the first 12 s and last 20 s. `tv.html`: `nameUp` is now true for the whole of an open-mic song. Guests' songs unchanged. Script parse checked; not seen on a TV yet.
- **Version 121 (first chat, 12:25 pm Dec 14): AN UPDATE WAITS FOR SINGERS AND FOR A BATCH; a batch survives a restart; Taylor Swift in the open mic.** (1) `apply.ps1`, first thing: if somebody's song is playing or waiting (`/api/state`: `now` that isn't `open_mic`, or a `queue`) or a batch is being lined up (`/api/info` `prep.running`), it `throw`s before changing anything; sync.ps1 logs "error: waiting, ..." and does not write version.txt, so it tries again every 15 minutes. `update-waiting.txt` remembers since when; after 3 hours it goes ahead anyway. The "Update Karaoke" button writes `update-now.txt` first (`update-now.ps1`), which skips the waiting once. Until now every version restarted the player mid-song (a guest, "Bob", was singing when this was written) and threw away whatever batch was running. (2) `barkaoke.py`: `prep()` keeps the batch in `prep_pending.json` (songs folder) until it is through; `prep_resume()` starts it again from the top 90 s after a restart (songs already on the PC go by at once; max 3 tries, max a day old). (3) Open mic: `GENRES["taylor"]`, `om_kinds()` adds it when the title or channel says "Taylor Swift" (`TAYLOR`); the chip is in bar-ticker's index.html. Why Taylor: bar-ticker's guest page now has every Taylor Swift song as a list (249), sent to this PC by hand at 12:05 pm (`/api/prep` answered `{"ok": true, "songs": 249}`, started on "karaoke: You Belong with Me") and fed again by the ticker's `taylor_batch`. Both `.ps1` files pass `tools/ps-check.py`; the PowerShell itself could not be run here. Python tested on a copy (batch file kept while running and removed after, pick-up after a restart, 3-tries and one-day limits, a broken file; Taylor by title / by channel / not James Taylor). Also in this version for the PCs that serve their own pages: bar-ticker's new guest page (Taylor Swift list, the lists as a grid).
  CONFIRMED on the basement PC at 12:05 pm (v120): `/api/audio` works on real Windows (HDMI "2 - INSIGNIA-TV (AMD High Definition Audio Device)", jack "Headphones (Senary Audio)" in use, volume 46; re-setting the same output and volume gave no error), every rebuilt song has its details back (`mend_left` 0), genres all sorted again.
- **Version 120 (first chat, 10:10 am Dec 14): THIS PC'S SOUND FROM THE PHONE (which output, how loud), for Karaoke Go's new admin page.** Andrew: "sometimes it will be playing from the 3.5 audio jack and sometimes it'll be HDMI so I don't want to be restricted ... I can turn up the volume of the PC. I can turn it down." `barkaoke.py`: `GET /api/audio` (`audio_view()`: `{"ok", "devices": [{"id", "name", "kind": hdmi/jack/bt/usb/"", "on"}], "volume": 0-100, "muted"}`, only outputs Windows shows as plugged in) and `POST /api/audio` (`audio_set()`: `{"device": id}` makes it Windows' default output for all three roles, the TV page's sound follows by itself; `{"volume"}` / `{"step": +1/-1}` the PC's master volume, turning it up un-mutes; `{"mute"}`). Done with **pycaw** (`AudioUtilities.GetAllDevices / GetSpeakers / SetDefaultDevice`), opened per call on the calling thread (`audio_do()`, CoInitialize / CoUninitialize, one at a time). `apply.ps1` adds `pycaw` to the pip line; until it is installed the answer is `{"ok": false, "error": "The sound controls aren't on this PC yet..."}`. `/api/info` `travel` now carries the traveller's own `name`. The pages that use it are bar-ticker's (see its HANDOFF, "KARAOKE GO gets its own name..."): this version makes each PC fetch them. Tested here against a stand-in for pycaw (list, switch, volume step / set, mute and un-mute, an unplugged output, COM closed again each time) and through the real web route; `apply.ps1` passes `tools/ps-check.py`. NOT tested on real Windows when this was written: see the line a later check adds below.
- **Version 119 (first chat, 9:35 am Dec 14): the Spotify words engine on the PC is OFF.** Andrew, told what had been flashing: "I don't think we do that at all right? Just the PC karaoke." Nothing is plugged into the PC for the engine to hear (`mic.err` "No mic plugged in"), and the ticker only hands it the words when Spotify sing-along is on outside karaoke mode (`EngineLink.wanted()`), which he doesn't use; when the engine doesn't answer the ticker does those words itself. `apply.ps1`: the "Karaoke Spotify words" task is registered and started only if `C:\ProgramData\karaoke\engine\on.txt` exists; otherwise the running engine is stopped and the task unregistered (its files are still downloaded, the firewall rule stays). To turn it back on: make that empty file and press Update Karaoke. apply.ps1 could not be run here (no PowerShell in the workspace): the change reuses lines already in the file, braces/quotes checked by hand; if the PC stops updating after this, look at update.log for a parse error and push a corrected apply.ps1 (it is fetched fresh every 15 minutes). CONFIRMED at 9:27 am on v118: 50 cut-off ids re-keyed ("put 50 songs back under their real ids"), word checks back (871 of 947 sing-alongs, 1,613 of 1,674 karaoke), mend running (real titles, channels and lengths coming back, about 2.5 s a song), spare copy written, the ticker's Basement hits list arrived (32 sent, 24 playable).
- **Version 118 (first chat, 9:25 am Dec 14): nothing flashes on the TV.** Andrew saw the taskbar and a window pop up and vanish, over and over. It was the Spotify words engine (bar-ticker's `ticker.py --engine`, pythonw, the logged-in desktop): with no line-in box plugged in it ran `ffmpeg -list_devices` every 10 seconds with no hidden-window flag. Fixed in bar-ticker's ticker.py (every child process gets CREATE_NO_WINDOW on Windows); this version makes the PC take that file, and gives `barkaoke.py` the same blanket (its own calls already passed the flag one by one). Not yet confirmed on the TV. Still visible by design: at every update the TV shows the desktop for a few seconds while the player and its full-screen page restart.
- **Version 117 (first chat, 9:20 am Dec 14): THE SONG LIST WAS WIPED BY A SUDDEN RESTART; repair + protection.** What happened: the karaoke PC went down hard at about 9:00:30 am Dec 14 (player.log and wordfinder.log both stop, word finder back 9:02:26, player 9:03:11; not an update, update.log's last run is 8:38; cause not known yet, Andrew was asked whether he unplugged it). `library.json` came back unreadable (it had been swapped in seconds earlier without being flushed to disk), the old loader turned that into `LIB = {}`, `scan_library()` rebuilt all 2,701 entries from the file names and saved that over the file. LOST for every song: channel, dur, genre/genre_raw/year (v114's overnight sort), added/played, `auto` (guest-picked). And the scan's greedy regex cut the id of the 46 songs whose YouTube id begins with "-" ("Title----j5BEmMk7Ro.mp4" became title "Title-", id "j5BEmMk7Ro"), so their words no longer matched. NOT lost: the 2,701 song files, the word finder's checks (859 of 947 sing-alongs still "words OK"), open_mic.json. The 8:48 batch died with the restart.
  The fix: `load_lib()` (library.json, else the spare `library.bak.json`; an unreadable file is copied to `library.broken-<when>.json`, never silently replaced); `save_lib()` flushes + fsyncs before the swap and calls `backup_lib()` (spare copy at most every 30 min, never from a list that lost a fifth of its songs); `scan_library()` reads the id like `yt_of()` / the word finder (first "---" an id and the ending follow) and logs "rebuilt from the song files" when it started from nothing; `fix_ids()` re-keys the cut-off ids (runs at the start of every scan); `mend_loop()` puts details back for any entry with no channel and no `mend` flag: length from the file (`file_secs()`, ffmpeg header) and the real title + channel from YouTube's oEmbed page (one small request a song, every 2 s, sing-alongs first, backs off 5 min on 429/5xx, waits while a guest's song is on), marks `mend` and `kept`; `purge_junk()` skips songs with no channel and songs marked `kept` (they were on the PC before the rebuild and had passed; `auto` can't be recovered); `genre_loop()` waits for a rebuilt song to be mended before looking its genre up. `/api/info` now has `mend_left` and `spare_min`. Whole repair: about 2 hours for 2,701 songs, sing-along genres back about an hour after it starts. Tested on copies: a list made to look like the damaged one (ids, titles, mend with a stand-in for YouTube incl. 401 and 429, junk check), six start-up cases (zeros, cut off, empty, both bad, healthy, new PC), the spare-copy rules, `file_secs()` on a real 7 s file, the oEmbed answer's shape (title, author_name). A later chat that wants a stricter junk sweep over the pre-Dec-14 songs must clear `kept`.
- **Version 116 (first chat, 8:35 am Dec 14): the song-loading batch can't be ended by one bad moment, and a busy library file isn't a "failed download".** Andrew: "Are we still loading music??" Reading player.log: (1) the 4:13 am Dec 14 batch stopped 70 songs into 335 with `RuntimeError: dictionary changed size during iteration` in `have_song()` (it walked `LIB` while a download added a song), so no sing-along was fetched that night (sing-alongs stayed at 969); (2) five downloads over two days were logged "download failed ... [WinError 5] Access is denied: library.json.tmp -> library.json" although the song had arrived (Windows won't swap the file in while the word finder reads it). Fixes: `lib_items()` = a locked copy of the library, used by `have_song()`, `search()`, `alts()` and `/api/info` (the others already hold LOCK); `prep()` wraps each song so one going wrong is logged ("prep: skipped one song") and the batch goes on; `save_lib()` retries the swap 10 times over 2.5 s and returns False instead of raising. Tested on a copy: walking the library while 4,000 songs are added (new way: no crash; old way: the same error), busy file (2 failures then saved; always busy: no error), a batch with a broken entry and a search that throws (both passes still ran). Also seen in the log, not fixed: "Crazy Rap (Colt 45) - Afroman" karaoke fails every batch (probably age-restricted). The other half of the answer is in bar-ticker: the open mic counted as "someone singing", so the 7 pm and 11 pm batches on Dec 13 never started.
- **Version 115 (first chat, 8:30 am Dec 14): open mic gets "Basement hits", and short lists stop running dry.** Andrew: "add to the genre basement played hits as well". `barkaoke.py`: `GENRES["basement"]`; `OM["hits"]` = [{track, artist}] sent by the TICKER (its plays.json, the count behind the Basement Top 10) in `POST /api/open_mic {"hits": [...]}` (saved in open_mic.json); `hit_ids()` finds them in the library by name + artist (apostrophes ignored, artist may be only in the channel name, no-artist entries must equal one whole side of "A - B"; cached on library size / list version / 10 min); `om_kinds(v, y)` adds "basement". `open_mic_pick()` rewritten around a short list: the picked genres are used only when they have at least `FEW` = 5 playable songs (else anything, and `om_view()["few"]` is true so the app says so), and "not the ones just played" is now the most recent two thirds of the pool (max 60) instead of a flat last-60, so a 15-song list keeps cycling instead of falling back to random. The numbers on the app's buttons now count only songs the open mic can really play (on the PC, words checked, not turned down). `om_view()` also gives `hits` (how many the ticker sent). Ticker side: bar-ticker `Plays.hits()` + `PiKaraoke.push_hits()`. Tested: matching and picking on a copy of the player with a made-up library; the real web route; a practice ticker sending its list to a practice player end to end (6 of 6 found, pick saved); app screenshot, no script errors. Not yet seen on the real PC.
- **Version 114 (first chat, 11:40 pm Dec 13): open mic by GENRE, and an on/off switch in the app.** Andrew: "add a random or select genre of music for karaoke, when nothing else is playing ... like today's country, rock, rap, random or select multiple". `barkaoke.py`: `genre_loop()` looks each library song up on Apple's free search (itunes.apple.com/search, one every 4 s, sing-alongs first, backs off 2 min on 403/429) and stores `genre` (bucket: country / hiphop / rnb / rock / pop / other), `genre_raw`, `year`; saves the library every 25. `GENRES` + `om_kinds()` ("newcountry" = country from 2019 on). `OM` {on, genres[]} saved in the songs folder as open_mic.json (replaces CFG open_mic for on/off). `open_mic_pick()` keeps only picked genres (all if none match yet). GET/POST `/api/open_mic` (`om_view()`: on, picked, per-genre counts, looked_up/total); turning it off skips an open-mic song that's playing. Ticker (bar-ticker): action `om` passes it through; app: 🎲 Open mic switch + chips Random / Today's country / Country / Rock / Rap / Pop / R&B (multi-select) at the top of the karaoke section. Tested: genre buckets and picks on a copy of the player with a made-up library; the app in the sim (screenshot, no errors). CONFIRMED LIVE 11:50 pm Dec 13: the PC installed 114 on its own 15-minute check, `/api/open_mic` answers, the Apple lookup works from the PC (107 of 969 sing-alongs sorted in the first minutes; country 95, of which 91 from 2019 on), and Andrew's pick (Country) was saved.
- **Version 113 (first chat, 3:40 pm Dec 13): lyric videos keep their own words.** Andrew: "I'm a Song" (Lyric Video) already had words on it, ours doubled them. `tv.html`: no word overlay when the playing title says "lyric(s)" / "lyric video" (`W.key` null). `barkaoke.py`: `LYRIC_VID`; `open_mic_pick()` prefers music videos and uses lyric videos only if nothing else is left. Checked the regex on three titles and that the TV script parses; not seen on the TV.
- **Open mic stopped after two songs (4 pm Dec 13) -- fixed on the TICKER side, no PC version.** The ticker couldn't look up `karaoke.local` ("Can't reach the karaoke PC at http://karaoke.local:5555"), so it stopped asking `/now_playing?from=ticker` and the watchdog ended the open mic after 60 s. bar-ticker 68a5c88: `PiKaraoke.base()` uses the number the name last gave (saved, fallback 192.168.4.100). See bar-ticker HANDOFF.
- **Version 112 (first chat, 3:10 pm Dec 13): open mic + a singer's song still downloading: a banner says who's up.** Andrew asked for it. `tv.html` `#omUp`, between the two top cards: "🎤 Drew is up next: <song>" and "Getting it ready (42%). It switches over as soon as it's ready" (or "Couldn't get that one. Pick another version" if the download failed). Shown only while the open mic plays and someone is in line. Checked in a headless browser with a stand-in player (screenshot: fits between the open-mic badge and the up-next card, no script errors); not seen on the TV.
- **Version 111 (first chat, 3:05 pm Dec 13): OPEN MIC.** Andrew: "if you are on karaoke mode and nothing in the queue, would be cool to start playing songs ... with words so if a song comes up they can just grab the mics." `barkaoke.py`: `CFG["open_mic"]` (on) and `open_mic_after` (45 s). `watchdog()`: nothing on, nothing ready in line, 45 s since the last singer's song ended (4 s after an open-mic song), and the ticker asked `/now_playing?from=ticker` in the last 30 s (= mode is Karaoke PC; Spotify jukebox leaves the PC quiet): `open_mic_pick()` plays a random sing-along whose words are checked (`WORDS_OK` 1), not in the last 60 open-mic songs or the last 20 sung, never `_wrong` / `_no_sound`; entry `who` "Open mic", `open_mic` True, straight to "play" (no up-next card). A singer's song that's READY ends it at once; so does the ticker going quiet for 60 s. Open-mic songs stay out of `history`; `public()` and `now_playing()` carry `open_mic`. `tv.html`: badge "OPEN MIC · Grab a mic and sing along", words as usual, and the join code (`#qr2`, copied from `#qr`) in the up-next card ("YOUR SONG NEXT · Scan to pick your song"), which stays up. Tested with a made-up library and a running watchdog (starts only with the ticker asking, picks only checked sing-alongs, gives way to a guest's pick, waits after a singer). NOT seen on the TV. No app switch yet: `"open_mic": false` in barkaoke.json turns it off.
- **Version 110 (first chat, 2:35 pm Dec 13): uploads with NO SOUND are caught and replaced.** Andrew: "This song has no sound" on "Zach Bryan - I Remember Everything (feat. Kacey Musgraves) Official Audio" (pyaSM0JmDg0). Checked from the PC's browser: the file has an AAC track that decodes, but every 10 s of all 227 s measured 0.0 loudness: YouTube had muted that upload. Same cause as the word finder's "listening heard 0 words" on it and on "Zach Bryan - Nine Ball (Official Audio) Country Music" ("0 of 25 lines sung"). Swapped the playing song to Zach Bryan's own upload ZVVvJjwzl6c (Wrong version: the silent one is in `_wrong`, file retired). Fix in `barkaoke.py`: `silent(path)` (ffmpeg volumedetect over the first 4 minutes; no sound track, or max_volume at or below -70 dB); every download is checked, and a silent one is deleted, marked (`no_sound_mark`: `_wrong`, `_retired`, `_no_sound`, out of `_chosen`), and a song someone picked gets the next best upload by `swap()`; a background fetch is simply fetched again by the next batch. `sound_check_loop()` sweeps the ~2,400 songs already on the PC once, one every few seconds while nothing is playing or in line, remembering each checked one in `_sound_ok`; silent ones are retired. Tested: `silent()` on made-up files (silence, a tone, a quiet tone, no sound track, a broken file, a missing file) and `no_sound()` with stand-ins. NOT seen on the PC; watch the player's log for "no sound in this upload".
  Same hour: the gaming PC helper IS connected (`voice.fast.helper`: on, DESKTOP-0UQJ73T, cuda, seen 19 s ago, 0 fails) but has had nothing to do since the word finder restarted at 12:53 pm: fast timing 928 done, 1 left (quick mode now 40 s a song on the PC itself over 802 songs).
- **Version 109 (first chat, 2:40 pm Dec 13): no code change here; it makes the PC copy the ticker's `ticker.py` again.** The PC's own test at 2:25 pm (`/api/standin?test=1`): `ok` false, "the pages stopped by themselves (exit 1)", `ValueError: Invalid format string` at a "%-I" date format (Linux-only). So the phone pages served by this PC (no ticker / travelling / trivia on the TV, versions 106-107) have NOT been starting. Fixed in `callis11/bar-ticker` `ticker.py` (`tfmt()`). After 109 installs, run the test again and fix whatever stops it next.
- **Version 108 (first chat, 2:25 pm Dec 13): the live-score chip on the TV sits in the top-left corner** when the singer's name isn't there (between songs, and during a song once the name has faded); under the name while it shows. Andrew's photo of the "Grab the mic" screen had it floating a quarter of the way down. `tv.html`: `.now.faded ~ .tvstrip { top:2.5vw }`. Not seen on the TV. Same hour: "Song playing but no words" was the fan mashup "Chris Stapleton ft Snoop Dogg - Tennessee Whiskey (Official Music Video)" (vmbktbYspSs), on the couldn't-fix list: words exist (47 lines, first at 58 s, shift 26.6) but the listening check puts them about 10 s out. He then used Wrong version and picked ANOTHER Snoop Dogg mashup upload (his photo: "Chris Stapleton ft. Snoop Dogg- Tennessee Whiskey ... getting ready"); the real record is "Chris Stapleton - Tennessee Whiskey (Official Audio)" 4zAThXFOy2c, 294 s. Idea not built: put the artist's own channel first in the Wrong version list.
- **Version 107 (extra-effort chat, ~1:40 pm Dec 13; Andrew: "Add trivia to it as well"): TRIVIA ON THE TV WHEN THIS PC SERVES THE PHONE PAGES ITSELF** (a travelling player always does; the home PC only while the ticker is unplugged). With a ticker on, nothing changes: the game stays on the ticker's LEDs.
  - `tv.html`: a trivia screen (`#trivia`, `triviaDraw`, `triviaTick`): the join screen with the code and who has joined, "get ready", each question with its four coloured answers, the clock and how many have answered, the right answer lit with the top scores, the scores between rounds, the winner. Only between songs: in the "up next" and "play" phases the song has the TV. The final scores step aside after a minute so the "grab the mic" screen comes back if the host never taps End.
  - `barkaoke.py`: `GET /api/game` (`game_view()`) passes on the game from the phone pages' program this PC runs (`ticker.py --standin`, port 8080); "off" when that isn't running.
  - The pages are bar-ticker's (`index.html`, `play.html`, behind `body.standin`): the guest page keeps 🧠 Trivia next to 🎵 Music, the host app shows the Trivia game card above the Music card, no "Name that tune" (it plays through Spotify on the ticker). This version makes the PC fetch them.
  - Tested here with the real player and the real `ticker.py --standin`: a whole game of two rounds played through the game's own web calls with three players, the TV photographed at every stage (join, ready, question, answer, between rounds, final), no page errors; the guest page and the host app at phone size (buttons shown, first visit lands on Music, the choice is remembered, a game started from the host's own buttons); a song up next takes the TV and the game comes back after it; ending the game brings the idle screen back. NOT tested: Windows and the real TV, real phones, team games on the TV (the board has a team layout that no test drew), the one-minute step-aside of the final scores.
- **Version 106 (extra-effort chat, ~1:45 pm Dec 13): A TRAVELLING PLAYER. The old mini PC goes to a friend's house and plays what this PC has prepared, pulled over Tailscale. `TRAVEL.md` has the whole picture: read it before touching any of this.** Andrew, noon Dec 13: "Let's build the mobile karaoke pi 4 1 gb that pulls songs from karaoke pc or generates from arcade pc." His three answers: Tailscale for the link home: YES. New songs: the karaoke PC builds them and the gaming PC helps, as today. And when told a 1 GB Pi would probably need its own TV screen written, he asked "Is old mini pc": so the Z83-V (Atom, 4 GB, Windows 10 Pro, off since Dec 10) is the traveller and the Pi stays a spare (he was told he can still say Pi).
  - **What 106 changes on THIS (home) PC: nothing you can see.** `barkaoke.py` gained a section "a travelling player": at home it answers `POST /api/remote/line` (a traveller's line: what's missing is fetched like a guest's pick, never put in this PC's line or on its TV), `/api/remote/files` (for the word finder), `/api/remote/words`, `/api/remote/ok`; `/api/info` has `"traveller"` (its name while one is calling). `wordfinder.py`'s `watcher()` asks the player for a traveller's files and treats them as in line. `apply.ps1`: `$travel` (travel.json) and `$small` (under 6 GB of memory) skip the voice-timing installs; this PC has 16 GB, so nothing changes here. Small tidy-ups on the way: a failed download can tell the guest why (`Sorry`), `do_switch` asks for the other version by its real title.
  - **What makes a PC a traveller:** `C:\ProgramData\karaoke\travel.json` (`{"home": "http://100.x.y.z:5555", "name": "karaoke-go"}`), written by `setup-travel.ps1`. With it the player asks home for searches, songs and words, serves the words port (5556) itself while the real word finder sleeps, always serves its own phone pages, and drops the copies sung longest ago when its drive runs low.
  - **Andrew's part (NOT done yet; he was given these steps at ~1:45 pm Dec 13):** Tailscale on this PC + `setup-link.ps1` (one firewall rule: port 5555 from Tailscale addresses 100.64.0.0/10 only); switch the old mini PC on (it updates itself through the hand-over; 4 GB, so no voice tools); Tailscale on it + `setup-travel.ps1` (renames it `karaoke-go`); "Disable key expiry" for both in Tailscale's admin page.
  - Tested here: two real players as home and traveller with a pretend YouTube and a pretend bad link, every case listed at the end of `TRAVEL.md` (`tools/travel-test/`). **NOT tested: Windows, Tailscale, the two setup scripts, the real TV page on the traveller, the old mini PC itself.**
  - **FIRST CHAT, after Andrew has done his part, please read and write under this line:** `http://localhost:5555/api/info` on this PC -> `"traveller": "karaoke-go"` while the old PC is on; `barkaoke.log`: "a travelling player is asking for songs: karaoke-go"; `update.log` for 106: "apply: ok", no error; on the old PC `http://karaoke-go:5555/api/info` -> `"travel": {"ok": true, ...}` and its `barkaoke.log`: "this is a travelling player; home is ...", "home is answering", then for a picked song "got ... from home (NN MB in NN s)" (that number is the home upload speed, nobody has measured it). Also whether the old PC came up by itself on a current version (it went through the bar-ticker hand-over like this PC did).
  - Open: the phone app's report cards and "words were off" show nothing on a traveller; the first switch between a song's two versions waits for a copy; no Pi version (see the last point in `TRAVEL.md`: the earlier claim to Andrew that a Pi 4 "drops most frames" was from a YouTube test and overstated for files played from the Pi itself; he was told).
- **Version 105 (first chat, 9:15 pm Dec 12): SING-ALONGS FIRST in the word finder; karaoke versions no longer hold up the timing work.** 9:00 pm reading: PC on 104; the 7 pm batch ran with the new sources ("prep: 208 downloads lined up from 377 songs, 27 not found" at 7:43 pm; asked 377, so the artist / wider-chart sources in the ticker work against the real Apple service); **1,419 songs** (818 karaoke versions, 600 sing-alongs), 155.8 GB free, 0 downloads waiting, one failed download (Crazy Rap karaoke again). BUT the word finder had 164 files waiting for first words and was reading karaoke versions one after another, and **fast voice timing had not moved since 11 am (done 373, left 112, failed 0); sing-alongs graded stood at 492 of 600 on disk (415 OK).** Cause: `queued_now()` was "any file waiting for first words", and `fast_one`, `borrow_one`, `plain_one` and `voice_one` all stand aside for it; each batch brings ~200 karaoke versions at 1-2 minutes each (the careful read), so the queue never emptied. Fix in `wordfinder.py`: `queued_now()` counts only sing-alongs and songs someone picked; the main loop takes the next new file sing-alongs first (a picked song still first of all). Karaoke versions get their first read when no sing-along work is left. Tested: `queued_now` on four cases; NOT seen on the PC. Next reading: `voice.fast.done` should climb again and `grades.kinds.sing.songs` approach 600.
- **Version 104 (first chat, 5:45 pm Dec 12): a batch may hold 450 songs (was 300).** Andrew: "I want to fill up that hard drive and I will buy a second one." The ticker (`callis11/bar-ticker`, `prep_popular()`) now also sends ten chart styles 200 deep and the best-known songs of artists the bar already plays; see that repository's HANDOFF. 5:23 pm reading: PC on 103, **1,162 songs** (668 karaoke versions, 494 sing-alongs), 160.1 GB free (about 19 MB a file, so room for roughly 4,000 more songs), 2 pm batch asked 256 / queued 94; word finder: 50 waiting for words, 112 sing-alongs waiting for fast timing (done 373, unchanged since 11 am because first words go first), sing-alongs 415 of 492 OK, karaoke versions 592 of 603. A SECOND DRIVE later means moving or adding a songs folder (`songs_dir`, one folder today): not built.
- **Version 103 (first chat, 11:15 am Dec 12): the word finder's "watcher" can't die any more.** `wordfinder.log` 9:27 am: "Exception in thread Thread-1 (watcher) ... FileNotFoundError" in `sorted(files, key=... os.path.getmtime(f))`: a song file was moved between the folder listing and its date being read while 270 downloads were arriving. That thread is the one that notices new songs (and what's playing / in line), so from 9:27 until the restart for 102 at 10:23 am no new song was picked up for words. Fix in `wordfinder.py` `watcher()`: each file's date is read with its own guard and the whole listing step is wrapped and logged. Syntax-checked only; not run on the PC.
- **11:00 am Dec 12 reading (first chat; it now works from this repository): THE 9 AM BATCH FETCHED KARAOKE VERSIONS, so version 97's fix works on the real PC.** PC on **102**. Library 648 -> **960** songs (karaoke versions 270 -> 512, sing-alongs 378 -> 448), 163.8 GB free, 0 downloads waiting. `player.log`: batch started 9:14 am, "prep: 270 downloads lined up from 267 songs, 23 not found" at 9:59; 300 "got" lines 8:38-10:55 am. Version 98's channel rules work too: got "The Killers - Mr. Brightside (Official Music Video)" and its karaoke version, "The B-52's - Love Shack (Official Music Video)", Since U Been Gone, Your Man, Still Into You, Baby It's Cold Outside. NOT fetched: "Summer of '69" (no "got" line). Likely cause, and a small flaw worth fixing: **the player restarted for 101/102 at 10:23 am and the download queue is only in memory**; 38 downloads were waiting at 10:10 am and 0 at 11:00 with the count short of 270+. The 2 pm batch will ask for whatever is missing again. Three failed: "Crazy Rap" karaoke (yt-dlp exit 1), "Total Eclipse of the Heart" official video (yt-dlp exit 1), "Designated Drinker" karaoke ("[WinError 5] Access is denied" on the file in karaoke-songs). Missed at 9 am (read at 10:10, the list was wiped by the restart): the junk play-history entries, karaoke versions of Been By Now, Act-a-Fool, Post Malone "Free"; sing-alongs Hallelujah (Jeff Buckley), Crazy Rap, Gunpowder & Lead, Don't Speak, You Never Even Called Me by My Name, 3AM, So What, Every Morning, Hell Yeah, All the Way, Poppy "End of You".
  Word finder at 11:00: busy, **206 songs waiting** for words (the new arrivals), 742 graded so far: A 4, B 361, C 147, D 217, F 13; sing-alongs 373 of 420 OK, karaoke versions 314 of 322 OK. Fast timing done 373, left 41, failed 0, 41 s a song, helper off. Borrowed words: fixed 23, 27 left to try, 20 couldn't. Tracebacks since 8 am: 56, of which 55 are "ConnectionAbortedError 10053" (a client hanging up); the other one not looked at.
- **Version 100 (extra-effort chat, merged 8:38 am Dec 12): A WAY TO SEE, ON THE REAL PC, THAT IT CAN RUN WITHOUT THE TICKER.** Nobody has a PowerShell window on the PC from afar and `update.log` only holds "applying version N / done", so neither version 91's nor 99's firewall change could be confirmed, and the PC's own pages had crashed 174 times on Dec 11 before anyone saw it. Two small things:
  1. `barkaoke.py` `standin_test()`, at **`/api/standin?test=1`**: starts the PC's own copy of the phone pages on a spare port (8081) exactly as `standin_loop` would, waits up to 25 s for `/play` and `/` to answer, stops them, and returns `ok`, `secs`, `guest_page` / `app` (`bytes`, `music_only`), `why` when not ok, the last 12 lines the pages printed (`log`, also in `standin\standin-test.log`), `firewall` (the file below), `front_door`, `ticker_up`, `ticker`, `addresses`, `tv_code`. The ticker stays on and nothing guests use changes (the test pages only read from the player).
  2. `apply.ps1` writes `C:\ProgramData\karaoke\firewall.txt` after setting the rules: one line per rule found for the five names (port, network setting, from, on), or "NO RULE", plus what each network is set to and the time.
  - Tested here with the real player and the real `ticker.py`: healthy pages -> `ok` true in 1 s, both pages `music_only`; pages that crash at start (the Dec 11 font error, made on purpose) -> `ok` false, "the pages stopped by themselves (exit 1)", the error in `log`; pages not installed -> `installed` false; the plain `/api/standin` unchanged. `apply.ps1` and every other `*.ps1` pass `tools/ps-check.py` (new: a syntax check with the tree-sitter PowerShell grammar, with its two known false alarms; NOT PowerShell's own parser).
  - NOT tested: Windows (the firewall.txt lines are proofread only: `Get-NetFirewallAddressFilter` / `Get-NetFirewallPortFilter` per rule), and two tests at the same moment (the second should answer "a test is already running").
- **Version 99 (extra-effort chat, merged 8:29 am Dec 12; Andrew's yes to the firewall change at 8:15 am): THE KARAOKE PC CAN GO TO A FRIEND'S HOUSE.** Andrew, 8:10 am: "For my personal set up the ticker is fine to host everything, if I take the karaoke pc to a friend's I want to be able to work without ticker app." Nothing changes at home. Two things stood in the way away from home:
  1. `apply.ps1`: the firewall rules "Karaoke front door" (80) and "Karaoke stand-in apps" (8080) were Private/Domain only. Windows sets a new Wi-Fi to Public, so no phone could have reached the PC. They are now made with the other three at the top of the file: `-Profile Any -RemoteAddress LocalSubnet`, new rule first, old one removed after. (This is the firewall question left open since Dec 11: answered yes.)
  2. `barkaoke.py` `is_ticker(ip)` + `ticker_answers()`: the PC decided "the ticker is on" when ANYTHING answered on port 80 at 192.168.5.0 or ticker.local. On someone else's network (another eero uses the same range) a printer or TV can have that address: the PC then never took over and sent every guest to that device. Now the device must serve the ticker's own `/manifest.json` ("Bar Ticker"). A clear "something else" (a page, a 3xx/4xx) = not the ticker; can't tell (slow, cut off, 5xx) still counts as the ticker, as before. The check goes straight to the device (no Windows proxy) and is one tiny fixed page every 15 s, no side effects on the Pi.
  - Tested here (`tools/away-test/`: `device.py` is the pretend device; two extra addresses on the loopback): `is_ticker` against seven kinds of device (page, other JSON, 404, redirect to https, 401 -> not the ticker; 500, silent -> can't tell). The real `barkaoke.py` + the real `ticker.py --standin` with a pretend printer at the ticker's address: the PC takes over after 45 s, `/` and `/play` come from the PC (`<body class="standin">`), the TV's code points at the PC. The SAME run with version 98's player: `ticker_up` true forever, guests sent to `http://<printer>/play`. With a real ticker program at the address: front door sends to the ticker; stop it -> the PC takes over; start it -> hands back. `apply.ps1` syntax-checked with the tree-sitter PowerShell grammar (same one pre-existing false alarm as version 98, and it does catch a removed bracket).
  - NOT tested: Windows. PowerShell could not be run in the cloud workspace (running the downloaded `pwsh` was blocked by auto mode). **And the stand-in has STILL never been seen running on the real PC** (see the version 88 note below): that is the one thing between Andrew and a karaoke night at a friend's.
  - **FIRST CHAT, when you next read the PC, please write under this line.** You have no shell there and `update.log` keeps nothing apply.ps1 prints, so version 100 (next item) makes it readable: open **`http://localhost:5555/api/standin?test=1`** on the PC (or `http://karaoke.local:5555/api/standin?test=1` from the home network; it takes up to 25 s). Want: `ok` true; `guest_page` and `app` each with `music_only` true; `log` without a Traceback; `firewall`: one line per rule name, five names, each "network setting: Any | from: LocalSubnet | on: True" (a second line for 80 or 8080 saying "Private, Domain" = the old rule was not removed; "NO RULE" = it was never made), and the line "this PC's network '...' is set to ..."; `ticker_up` true and `ticker` 192.168.5.0 at home. Also the player's log: no "answers but it isn't the ticker" line at home.
  - For Andrew, the real test at home: unplug the ticker for two minutes, wait for the TV's code to work, scan it. Away from home: join the Wi-Fi on the PC, give it a minute (for the first 45 s the front door still points at the ticker), scan the TV's code; the remote app is the same address without `/play`. Song search and new songs need internet; the jukebox/Spotify side needs the ticker; with no gaming PC the karaoke PC times words itself.
- **THE MOVE TO ITS OWN REPOSITORY: DONE on Dec 12, about 9:10 am (see the top of this file). Andrew said YES at 8:08 am; name `barkaoke`, public. He created the empty repository himself at 8:57 am: this chat's GitHub connection cannot create one on his account ("403 Resource not accessible by integration", also with his "Create repositories: always allow").**
  - **The whole move is a script: `tools/move-to-barkaoke/` in bar-ticker (README.md there has the design, the procedure, the checks and what to do if it goes wrong).** `move.py new` builds the new repository from a full clone (history carried, addresses switched, PC version = current + 1); `move.py old` turns `karaoke-pc/` here into the hand-over. Whoever runs it: fetch main first, it takes the PC version from main, so it can be run after more karaoke commits land here.
  - In short: bar-ticker's `apply.ps1` becomes a hand-over that runs the new home's `apply.ps1` only after PowerShell's own parser on the PC accepts it (else it errors and the PC stays as it is, retrying every 15 min); the new home's `apply.ps1` installs a new `sync.ps1` (parser-checked, old one kept) that checks the new home, keeps everything `apply.ps1` prints in `update.log`, and still watches this repository's `karaoke-pc/pc-version.txt` as a safety net; the gaming PC's helper follows by itself through a frozen `fastvoice.py` left here; the old setup lines become one-line forwarders. The phone pages and `ticker.py` stay here and stay shared.
  - Tested Dec 12 on scratch copies of the real repository: both halves of `move.py` (163 commits of history; player, word finder, slow tool and TV page byte for byte unchanged); the helper following the move in five cases with the real program. NOT tested: PowerShell actually running (blocked in the cloud workspace), so the three scripts are proofread and syntax-checked only.
  - **After the move, from Andrew (8:12-8:18 am): he wants the code PRIVATE and will pay for GitHub Pro "to get code private but keep sites going."** Looked up: GitHub Free serves Pages from public repositories only, Pro also from private ones, and the site itself stays public either way (only the code is hidden). Claude needs no new connector: private repositories go through the same GitHub connection, the Claude GitHub app just has to be allowed to see them (there are reports of private repositories on personal accounts not showing up, so try one first). It is a separate job AFTER the move: the karaoke PC, the gaming PC and the Pi all download without a login today, so each needs a read-only key first (Andrew types it himself; send it only to `raw.githubusercontent.com/callis11/`), then test with barkaoke made private for a few minutes (it can be flipped back), then the rest. `ticker.py` also reads `alerts/alerts.ticker` by its raw address and the Spotify return page is `callis11.github.io/bar-ticker/spotify.html`. Do not make anything private before that.
- **Version 97 (first chat, 8:20 am Dec 12): THE BATCHES HAVE NEVER FETCHED KARAOKE VERSIONS SINCE ONE ODD UPLOAD CAME IN, fixed.** The 4 am batch ran (`prep`: at 04:04, asked 270, queued 179, done 540, 17 missed; "prep: 179 downloads lined up from 270 songs, 17 not found" at 4:42; all 179 arrived by 4:50 am, one failed: "VALHALLA CALLING"; downloads flowing, no emoji crash). Library 469 -> **648** songs, but ALL 179 were sing-alongs: karaoke versions stayed at 270. Cause: the library has a karaoke upload titled "Karaoke | Pour Me A Drink Post Malone with backing vocals ..."; `song_name()` took the part before the "|" ("Karaoke"), stripped that word and returned "", and `have_song()` tests "is one name inside the other", which is true for "" against every song. So `have_song(x, "karaoke")` was True for everything: `prep()` skipped every karaoke version, and so did the twin fetch at line ~760 (the karaoke version fetched for a new sing-along). Fix in `barkaoke.py`: `song_name()` uses the first "|" part that says anything; `have_song()` ignores titles that boil down to under 2 letters. Tested on a made-up library. NOT seen on the PC: the 9 am batch (or 2 pm) should now queue karaoke versions for the ~180 new songs; read `prep.queued` and `kinds.karaoke`.
  Missed at 4 am (all sing-alongs, none found that passed the picker): Love Shack, Mr. Brightside, Your Man, Since U Been Gone, Hallelujah (Jeff Buckley), Crazy Rap, Still Into You, Gunpowder & Lead, Baby It's Cold Outside (Buble), Summer of '69, Every Morning, Never Said Goodbye, Our Turn To Learn, All the Way (BigXthaPlug), plus three junk entries that came from play history (a Voice contestant clip, a fan upload, "I Remember Everything Official Audio" as a title). **Looked, and fixed in version 98 (8:35 am):** searched on the PC: "Mr. Brightside (Official Music Video)" is on the channel "TheKillersMusic" and "Love Shack" on "RHINO", neither counted as trusted; "Summer of '69" is posted as "Summer Of 69" and the batch's word test kept the apostrophe. `trusted_channel()` now also trusts the artist's name with a word stuck on (music, tv, band, official ...: `OWN_TAILS`) and a channel whose whole name is a record label (`LABELS`); the batch compares words without apostrophes. Tested on 20 channel names (fan / lyrics channels and "Island Life Vlogs" stay untrusted). Not seen on the PC.
- **Version 96 (extra-effort chat, merged ~3:15 am Dec 12 on Andrew's "merge and push without asking"): FAILING SING-ALONGS GET THE WORDS OF ANOTHER VERSION, PLACED BY THEIR OWN SINGING. The job in `TASK-borrow-words.md` is built and on main. NOT yet seen on the real PC. Full notes: item 26 below ("Done" list). FIRST CHAT, when you next read the PC, please write under this line:**
  1. PC version (96?) and any Traceback or "borrowing words:" error line in the word finder's log.
  2. `/status?grades=1` -> `voice.borrow`: `fixed`, `from`, `improved`, `left`, and the whole `couldnt` list (each has `why`, with the song's "% of its lines sure"; the bar to pass is 85).
  3. The log lines "borrowing words, try N", "FIXED with borrowed words", "has words now, not proven on time", "couldn't fix it with borrowed words" for the 24 failing songs, especially the two with no words (In The Air Tonight HD Upgrade, Nine Ball Country Music).
  **ANSWERS, read by the first chat at 8:00 am Dec 12:**
  1. PC version **96** (applied 3:07-3:08 am). The only Tracebacks since are 3 x "ConnectionAbortedError 10053" (a client hanging up). No "borrowing words:" error line.
  2. `voice.borrow`: on true, **fixed 23**, from {"own": 15, "lyrics site": 5, "copy": 2, "captions": 1}, improved 3, left 0, bar 85. `couldnt` (23): has words now but under the bar: In The Air Tonight HD Upgrade (copy, 81%), Jolene (lyrics site, 81%), Shout Pt. 1 Mono (lyrics site, 78%); found but not enough: Heartbreak Boots (captions 69%), WAP (own 78%), Ain't It Fun (own 82%), Levitating (own 83%); none fits: Choosin' Texas Behind The Scenes (38%), the 1 Hour I Remember Everything (27%), Act-a-Fool (15%, 4 sets), I Remember Everything Official Audio (0%), McArthur (24%), I Can't Love You Anymore (37%), Nine Ball Country Music (copy, 0%), Tennessee Whiskey ft Snoop Dogg (29%), Tequila on Ed Sullivan (50%), At Last (33%), Push It Re-Recorded (62%, 4 sets), I Hope (26%, 4 sets); no other version with words: HUNTR/X Golden, 40 Years of I Love Rock 'n' Roll, Carly Rae Jepsen Vevo GO Shows, Olivia Dean So Easy Live Lounge (and "Man I Need" Live Lounge in the log).
  3. Of the first chat's 24 (3:09-3:35 am): FIXED 13: RAYE Joy, Ring of Fire (lyrics site, 15 lines not sung here left out), All Summer Long, Plush, Country Roads, Last Night, Something In The Orange (32 lines, 1.0 sure), Somethin' 'Bout A Woman (lyrics site), I'm Gonna Love You (copy: its karaoke version), Spin You Around, Darlin', Choosin' Texas Official Video (copy), Heartbreak Warfare (lyrics site). Words now, not proven: In The Air Tonight HD Upgrade (copy of the 2016 Remaster, 31 lines, 0.806), Jolene. Couldn't: the rest listed in 2; **Nine Ball (Official Audio) Country Music: "only 0 of its 25 lines are sung in this video"** with the good copy's words, so that upload is probably not the song (or has no singing): one for Wrong version. A second pass at 7:02-7:25 am on the 4 am batch's new songs fixed 10 more (Wonderwall, Ain't No Mountain High Enough, Como La Flor, Margaritaville with JJ Watt (captions of another upload), Endless Love, A Holly Jolly Christmas, Home Sweet Home, Shine, Stand By Your Man 1975, And I Love You So).
  Report cards at 8:00 am: 641 songs; A 3, B 343, C 111, D 172, F 12; sing-alongs **354 of 377 OK** (was 175 of 199), karaoke versions 258 of 264. Fast timing done 371, left 0, failed 0, 41 s a song; `fixable` empty; helper off.
  4. Sing-alongs OK before and after (it was 175 of 199). It must not go DOWN; no passing song is touched by design.
  5. How long a try takes on the karaoke PC (the "(N s)" at the end of each line).
  If most misses sit between 70 and 85% sure, the bar can be lowered without a new version: `wordfinder.json` `"borrow_ok": {"sure": 0.8}` (measured: the 0.80-0.85 band had 85% of lines on time, worst song 70%).
- **Andrew, 2:14-2:21 am Dec 12: the karaoke PC "has turned into its own thing ... should be able to live on its own ... the arcade PC is special to my setup, not everybody's ... I want my setup all integrated but also [the karaoke system] living on its own." NOT started. A plan was put to him at 3:15 am (new repo for the karaoke system; the PC's updater moved over in two safe steps; the phone remote and guest page served by the PC itself, with the ticker and the gaming-PC helper as optional add-ons; a separate chat/Project). Wait for his yes before moving anything: the PC and the ticker both update themselves from this repo.**
- **Andrew, 2:32 am: "Nine Ball was great earlier today with the music video, a little behind and some off on lyric breaks, but overall singable."** That is the voice-timed copy (DG3pGOvbIqc). "A little behind": lines are shown 0.15 s before they're sung (`voice_lead`); showing them earlier is one number, not changed. "Off on lyric breaks": the first line after an instrumental break; the loose placement (item 26) handles breaks better on the test songs, but it is only used on failing songs for now.
- **(DONE, version 96, see the first item.) The brief was: EXTRA-EFFORT CHAT: YOUR JOB IS IN `TASK-borrow-words.md` (written 2:10 am Dec 12).** Fix the 24 sing-alongs that still fail by taking the words from another version of the song and letting fast voice timing place them on our video. You own `wordfinder.py`, `fastvoice.py` and `voicealign.py` while you do it; the first chat stays out of them and reads the PC for you. Karaoke versions are out of scope (version 95: they play with their own words).
- **The 24 sing-alongs that still fail, read 2:05 am Dec 12 (PC on 95: karaoke versions OK 258 of 264, sing-alongs 175 of 199), and Andrew's idea for them: "use a cover of the real song to get the words and then match the song". NOT built.** Four kinds:
  (a) NO WORDS, 2: Phil Collins "In The Air Tonight" (Official Music Video HD Upgrade), Zach Bryan "Nine Ball (Official Audio) Country Music". Both have ANOTHER COPY IN THE LIBRARY with good words (the 2016 Remaster; "Zach Bryan - Nine Ball").
  (b) TIMING GOOD, WORDS POOR (on_time A, words D, via voice: the words were written down by listening), 3: "Somethin' 'Bout A Woman", Cody Johnson "I'm Gonna Love You", John Mayer "Heartbreak Warfare".
  (c) THE VIDEO ISN'T THE RECORD'S LENGTH, so lyric-site times can't fit, 7: Ring of Fire (-28 s), Take Me Home Country Roads (-24), Act-a-Fool (-69), Heartbreak Boots (+42), Chase Matthew "Darlin'" (+280), Tennessee Whiskey ft Snoop Dogg (-18), the 1 Hour "I Remember Everything" (+3594).
  (d) RIGHT LENGTH, TIMING OFF and voice timing didn't settle it, 9: Jolene (0 of 6 parts), Kid Rock "All Summer Long" (4/7), "Last Night" (2/5), STP "Plush" (2/9), "Something In The Orange" (2/7), RAYE "Joy" (4/9), "Spin You Around" (1/7), HARDY "McArthur" (0/8), "I Remember Everything" Official Audio (unclear 0/8). Plus 3 "not checked" yet (Been By Now Official Video, I Can't Love You Anymore, Choosin' Texas).
  Plan, in order: 1. BORROW THE WORDS FROM ANOTHER UPLOAD OF THE SAME SONG (first from the library, then a lyric video / cover / the karaoke version found by search): take only the TEXT, then let fast voice timing place it on this video's own singing. Fixes (a) and (b), and gives (c) words that don't depend on the record's length. 2. For (c) and (d), where the words are right but won't line up: try the album-audio upload as the sing-along (its length matches the lyric site exactly), or keep the video and trust voice timing over the lyric site when `len_diff` is big. 3. What's still failing after that goes on a short list in the app for Andrew's Wrong version button.
- **Ticker only, no PC version (first chat, 2:05 am Dec 12, Andrew: "minimize the wait between songs ... as many as possible pre-analyzed", only the few nobody thought of worked out on the spot).** The ticker already sent the PC a batch at 4 am and 2 pm (`prep_loop`); the button was never needed for that. Now: 4 am always, plus 9 am, 2 pm, 7 pm and 11 pm when no song is playing or in line on the PC (`pc_singing()`, was "not karaoke mode"). Bigger batches: favorites 45 -> 60, charts 20 -> 40 (with the 40 most-played and the 151 guest-list songs that is at most 291, under the 300 limit). `prep_popular()` returns 0 without using up a batch while the PC's last one is still running. Not tested beyond a syntax check; the first automatic batch with the guest lists is 4 am Dec 12: read `/api/info` -> `prep` and `player.log` ("prep: N downloads lined up from M songs, K not found") after it.
- **Version 95 (first chat, 1:55 am Dec 12, Andrew's decision): karaoke versions are "what's out there"; the work goes into sing-alongs.** Checked first: `tv.html` only draws OUR words over sing-alongs (`wordsFor`: `kind === "video"`); a karaoke version plays with its own built-in words and wipe. So `wordfinder.py` has a new `plays_fine(g, video)`: a sing-along must be `acceptable()`, a karaoke version is fine unless it has no words on it (`words` F). Used for: `push_until_ok` (no more "trying another upload" for a karaoke version just because the lyric site's line times are off its wipe; that fetched 100+ uploads on the night of Dec 11), the report cards' `ok` / `kinds` counts / `acceptable` total and so the guest page's "words checked" mark, and the review's better/same note. The letter grades are untouched and still say how well our copy lines up. `acceptable()` itself and every sing-along rule are unchanged. Tested: the rule on four cases only. NOT seen on the PC. Expect karaoke versions OK to jump from 62 of 264 to nearly all. The per-line-wipe idea below is shelved unless karaoke words on the LED ticker turn out to matter (Andrew was asked, didn't say).
- **Version 94 (first chat, 1:45 am Dec 12): THE PLAYER'S BACKGROUND DOWNLOADS DIED AT 10:01 PM Dec 11, fixed.** `player.log`: `UnicodeEncodeError: 'charmap' codec can't encode character '\U0001f3a4'` in `log("got", title)` (a karaoke upload whose title starts with a microphone emoji; the log file is opened in cp1252), raised again inside the download loop's own `except`, so "Thread-1 (loop)" ended. From then on nothing in the background was fetched: at 1:36 am `/api/info` showed `downloads_waiting` 111 and still 469 songs. Guests' own picks were not affected (second thread). Fix in `barkaoke.py`: `log()` never raises (stdout/stderr set to errors="replace", ASCII fallback), each pass of the download loop is wrapped so the thread can't end, `jobs.remove` guarded; `apply.ps1` opens player.log and engine.log as UTF-8. Tested here with a cp1252 log and an emoji title. The player restarts for 94, which drops the 111 queued alternates (they were "another upload" tries, see below); not re-requested.
- **What the overnight review did Dec 11 9:22 pm - Dec 12 1:36 am (read by the first chat; NOT changed).** `review`: looked 242, better 198, same 44, swapped 1. It re-read the karaoke versions start to finish and many came out LOWER: 23 "A -> D on time", 13 "A -> C", 14 "A -> B". Report cards went from karaoke versions 109 of 264 OK (11 pm) to **62 of 264** (1:36 am); overall A 2, B 217, C 88, D 148, F 8; sing-alongs unchanged at 175 of 199. Cause: the quick grade gives "on time" from how many lines agree with the screen (`agree` >= 5 -> A); the careful pass measures each line against its own color wipe (`check.line_err`), and for most of these the lyric site's line times are 0.3-1.3 s off this upload's wipe (14 caches read: line_err 0.14-1.34 on 7-24 lines, cover 0.71-1.0). So the lower grades look honest, not a bug. ONE looked wrong: "I'm A Little Crazy" got D from `line_err` 2.26 on only 2 lines (cover 0.29) while 14 lines agree; `grade()` only softens A to B on low cover and lets a D from 2 lines stand. For karaoke versions `careful_one()` takes the new result without comparing grades (the docstring says otherwise). Each D then asked for other uploads ("trying another upload", 102 times since 11 pm), which is where the 111 queued downloads came from. **Andrew's answer, 1:42 am Dec 12: on karaoke versions he reads OUR words, so their timing matters as much as a sing-along's; and he points out the difference: a sing-along has the singer's voice to time against, a karaoke version has none, so the on-screen color wipe is the only clock.** NOT built, the idea to test next: in `_words_for_file` the careful pass already has `pairs` (each line's lyric-site time and the shift measured from its own wipe) but places lines with one shift for the song (or `shift_map` when it drifts) and only REPORTS the leftover as `line_err`. Put each measured line on its own wipe (t + its own shift), give unmeasured lines their neighbours' shift (as `voice_merge` does for sing-alongs), and throw out a measurement that breaks from its neighbours. Risk: one wipe reading is only good to about a quarter second at 4 frames a second and can latch onto the line appearing instead of the wipe starting, so test on songs Andrew has judged by ear before it replaces anything.
- **Version 93 (first chat, 7:40 pm Dec 11, on Andrew's "Yes"): "get popular songs ready" now also fetches every song on the guests' page lists.** `ticker.py` `guest_lists()` reads the lists out of `play.html` (USA Top 100, Everyone sings, Easy first song, Country, Duets, 90s & 2000s, Christmas: 151 songs without repeats) and `prep_popular()` sends them after the 40 most-played and before the favorites batch and the charts. One press now sends up to 300 songs (`PREP_MOST`; the PC's `prep()` limit raised from 100 to 300 to match). Tested: the list is read correctly from the real page (151 songs, apostrophes and brackets intact). NOT tested: a real press. Andrew has to tap the button in the app once the ticker and the PC have the update; `/api/info` -> `prep` on the PC shows asked / queued / done / missed.
- **THE SECOND CHAT CLOSED AT 6:30 PM DEC 11 (Andrew: "Update handoff and changing chats"). Everything it built is on main; main = karaoke PC version 92. In one place:**
  - **What it shipped today (all merged on Andrew's "Yes"):** 83 fast voice timing (`fastvoice.py`) · 85 its speed settings · 87 the helper on the gaming PC (`setup-helper.ps1`, now working: about 10 s a song on a Quadro P620) and "only the next 3 in line" · 89 the fast way IS the voice timing, the slow way is a backup, nothing is held for it; report cards go through the ticker (`/api/wf`) · 90 the look-only lyrics check ("📖 Words a computer heard") · 91 firewall rules for 5555/5556/5557 hold on any network setting, home network only · 92 the lyrics-site search drops "(feat. ...)", "ft ...", "Official Audio" and the like, and no-words songs with such titles get one more look.
  - **NOT yet confirmed on the real PC: versions 89, 90, 91 and 92.** The list of what to read is the next item. Version 91 is PowerShell that could not be run before it shipped (proofread only): look at it first. The last reading anyone took was the first chat's at 5:50 pm (PC on 89, helper on).
  - **Waiting on Andrew:** (1) (DONE in version 99, he said yes on Dec 12.) The same firewall change for "Karaoke front door" (80) and "Karaoke stand-in apps" (8080). (2) After the PC updates: are the couple of songs where he noticed missed words in the "📖 Words a computer heard" box? If the box says "None", what he saw is timing on hard passages or the search bug fixed in 92, not heard words. (3) His 6:05 pm song, "Zach Bryan - I Remember Everything (feat. Kacey Musgraves) Official Audio": does it have words after 92?
  - **Next to build, in this order:** (a) whatever the readings show is broken; (b) redo heard songs for which the lyrics check now finds TIMED words (`pl.timed` and `pl.good`): today it only reports them; (c) step 2 of item 25, filling heard words from the site's plain words and letting the fast way time them (plan and the measurements are in item 25); (d) the 17-or-so songs the slow way finished without using its result (`va.use` ""): let the fast way take them; (e) a way for the helper and the karaoke PC to find each other that doesn't depend on names or a fixed address.
  - **How to test without the PC:** `tools/voice-tests/` (new) holds this chat's test scripts and a README: the 20 hand-timed songs, the pretend karaoke PC, stand-ins for the player, the slow tool and the lyrics site, and the app's report cards in a real browser. The slow tool and lrclib.net can't be reached from a cloud sandbox; Windows can't be tested there at all.
  - **Rules that held all day:** push a `claude/...` branch, then ask Andrew before merging to main (the permission system refused every merge he hadn't said yes to; after his yes it goes through). No force-push. Bump `karaoke-pc/pc-version.txt` for any PC change (no newline at its end). The other chat takes version numbers too: fetch main right before committing. Say what was tested and what wasn't. This chat could not see the PC (no computer link, the desktop app's browser can't be added mid-conversation, and scheduled messages are refused), so a new chat that should watch the PC has to be started with the computer linked.
- **>>> FIRST CHAT, PLEASE READ THESE ON YOUR NEXT LOOK AT THE PC AND WRITE THE ANSWERS RIGHT UNDER THIS ITEM (with the time). Andrew at 6:21 pm Dec 11: "Monitor and report, I am not able to." The second chat cannot see the PC (no computer link; the desktop app's browser can't be added to a chat already under way), and it cannot wake itself on a timer either (scheduled messages are refused in that conversation). SO THE MONITORING ANDREW ASKED FOR HAS TO COME FROM YOU: please watch the PC through tonight's updates and report to him directly, and write the readings here too. The second chat reads this file whenever Andrew next writes to it, and will fix anything these readings show is broken.**
  1. PC version now (`/api/info` on 5555). Main is 92.
  2. Version 91, firewall: in `C:\ProgramData\karaoke\update.log`, the three lines "firewall: '...' (port ...) allowed on any network setting, home network only" (or "left as it was: ...") and the line "network '...' is set to ...". Then: does the ticker still get words, does the app still say Connected, is the helper still on (`voice.fast.helper.on`)?
  3. Version 92, the search fix: `/words?title=Zach Bryan - I Remember Everything (feat. Kacey Musgraves) Official Audio` on 5556: `status`, how many `lines`, `via`, `grade`. In the word finder's log: was that song looked up again, and what did it say ("words from ...")? Were other songs with no words looked up again, and how many got words?
  4. Version 90, the lyrics check: the whole `voice.plain` block from `/status?grades=1` (heard, looked, found, good, timed, missing, the songs by name), and any "lyrics check:" lines in the log, especially "the lyrics site didn't answer".
  5. Version 89: `voice.slow` (should be "backup"), `voice.backup_left`, how many in `fixable`, whether any slow "voice timing" job ran, and any Traceback or error in the word finder's log since 5:30 pm.
  6. Fast timing: `done` / `left` / `failed`, `steps.helper`, `secs_a_song`.
  **ANSWERS, read by the first chat at 6:28 pm Dec 11 (PC reached through the computer link):**
  1. PC version **92** (applied 6:22-6:23 pm; 91 applied 6:07-6:08 pm; 90 never applied by itself, the PC went 89 -> 91).
  2. Firewall (91): **`update.log` has NO firewall or network lines.** It only ever holds "applying version N" / "done"; whatever apply.ps1 prints is not kept there, so 91's rule change can't be confirmed from the log. Not checked: the rules themselves (no shell on the PC from here). **The helper is OFF** (see 6). Ticker words / app "Connected": not looked at.
  3. Search fix (92): **works.** `/words` for 'Zach Bryan - I Remember Everything (feat. Kacey Musgraves) Official Audio': `status` ready, 44 lines, `source` video, title "I Remember Everything", grade overall C (words B, on_time C, vcheck "unclear" 0 of 8 parts, speed A). Log 6:27:07 "listening heard 0 words, not enough to place the lines", 6:27:08 "words from lyrics site: singing check says unclear". Four more no-words songs were looked up again 6:26-6:28 pm and all got "words from lyrics site": the 1 Hour Version of the same song (unclear, 5 ok 1 off), Luke Bryan "Country And She Knows It" (ok), Shaboozey & Jelly Roll "Amen" Visualizer (unclear), Miss Papaya "Hero" (unclear, worst 6.8 s).
  4. Lyrics check (90): `voice.plain` = on true, heard 10, left 6, looked 4, found 2, good 2, timed 2, missing 0.24, waiting 0. Found and good: Fleetwood Mac "Dreams" (match 0.85, 54 of the site's 234 words not heard, timed true) and Ole 60 "Thoughts of You" (match 0.76, 42 of 175, timed true). Looked, nothing usable: Jason Aldean "How Far Does A Goodbye Go" (Behind The Scenes), Teddy Swims "Lose Control" (Billboard awards). Not looked yet: Heartbreak Boots, Let Him In Anyway (Behind-The-Scenes), McArthur (Lyric Video), the other "How Far Does A Goodbye Go", Loving You On My Mind (YouTube's captions), Stand By Me. Log: at 6:08:47-52 pm nine songs in a row got "lyrics check: the site has no words for it" inside 5 seconds, straight after the restart for 91, INCLUDING Dreams and Ole 60 which were later found; that looks like the site not answering being counted as "no words". No "didn't answer" line.
  5. Version 89: `voice.slow` "backup", `backup_left` 16, `fixable` 4 (m2JFe1g__HU, pyaSM0JmDg0, 7syQR4YNs_c, PsqhicTooMM), no slow job ran since 5:39 pm, **no Traceback** in the word finder's log since 5:39 pm.
  6. Fast timing: done 182, left 5, failed 0, `secs_a_song` 48; used lines 110, fill 23, not used 23. `steps.helper` {"n": 19, "total": 8, "start": 2, "sep": 3, "listen": 3, "device": "cuda"}; quick n 145 total 48. Report cards: 437 songs, A 1, B 268, C 63, D 90, F 15; acceptable 270; sing-alongs 162 of 192 OK (was 98 of 198 at 4:39 pm); karaoke versions 108 of 245.
  **7:15 pm reading (first chat's check-in):** PC still on 92. No Traceback since 6:28 pm; only 25 log lines in 47 minutes (the PC is mostly idle). **Helper still OFF** (`on` false, `seen_ago` null, no "a helper is here" since 5:48 pm): Andrew has not re-run the setup line yet, or the gaming PC is asleep. Fast timing: done 191, **left 0**, failed 0; used lines 113, fill 23, not used 25; all jobs since 5:55 pm on the karaoke PC (29-168 s). `fixable` **empty**. `backup_left` 18, no slow job ran. Lyrics check: heard 12, left 0, looked 12, found 3, good 3, timed 3 (Dreams at 6:53 pm: 81% of 199 heard words in the site's record, 72 of 234 not heard). Report cards: 445 songs, A 1, B 272, C 68, D 90, F 14; acceptable 277; sing-alongs 169 of 199 OK; karaoke versions 108 of 246. Weak ones seen in the log: "I Remember Everything" Official Audio 0.0 of its lines sure, its 1 Hour Version 0.432 (168 s), the Gavin Rossdale Howard Stern clip 0.202.
  **8:46 pm reading (first chat's last check-in tonight; no more are scheduled):** PC on **93** (applied 7:37-7:38 pm). No Traceback since 7:15 pm, 20 log lines in 90 minutes, PC idle. Helper still OFF (expected until Sunday). Fast timing done 196, left 0, failed 0; `fixable` empty; `backup_left` 18. Report cards: 445 songs, A 1, B 272, C 73, D 90, F 9 (was 14); acceptable 282; sing-alongs 174 of 199 OK (was 169). **"Get popular songs ready" has NOT been pressed since 93 arrived:** `/api/info` `prep` is {running false, at null, asked 0}; still 450 songs, 175 GB free.
  **11:01 pm reading (first chat, Andrew asked):** PC on 93, word finder idle at that moment, helper OFF. 469 songs (karaoke versions 251 -> 270, sing-alongs 199), 6 downloads waiting, 174.6 GB free. **The new songs are NOT from the popular-songs button** (`prep` still {running false, at null, asked 0}: never pressed): since 9:22 pm the PC has been re-checking karaoke versions that grade D and fetching other uploads of them ("grades D/D/D, trying another upload"), for the songs sung today (Friends in Low Places, Zombie, Dreams, I Wanna Dance with Somebody, Play It Again...). Report cards: 463 songs, A 1, B 272, C 78, D 104, F 8; sing-alongs 175 of 199 OK; karaoke versions 109 of 264 OK. Fast timing done 197, left 0, failed 0. One slow backup job failed at 9:22 pm ("took too long", the 1 Hour Version of I Remember Everything); `backup_left` 18 -> 9. The 19 Tracebacks since 8:40 pm are all "ConnectionAbortedError 10053" (a phone or the ticker hanging up mid-answer), nothing else.
  **Andrew, 7:28 pm Dec 11: he can't get to the gaming PC until SUNDAY (Dec 13).** The helper stays off until he runs the setup line there again (admin PowerShell; closing that window does not stop the helper, it runs as a scheduled task). Until then the karaoke PC times new songs itself, 30-50 s each. On Sunday: confirm `voice.fast.helper.on` and "a helper is here" in the log, then that it survives a version bump.
  **THE HELPER DIED AT 5:53:48 PM AND NEVER CAME BACK.** Log: 5:48:54 "a helper is here: DESKTOP-0UQJ73T at http://192.168.4.38:5560 (cuda)", 19 jobs at 4-22 s, then 5:53:48 "didn't do it (ConnectionResetError)" mid-job and 5:55:08 "timed out"; no "a helper is here" after the PC's restarts at 6:08 and 6:23 pm. 5:53 is when version 90 reached main: the helper stops itself on a new pc-version (`os._exit(3)`), and Windows does not start a scheduled task again just because its program ended, so it stays off until a reboot. FIXED in `setup-helper.ps1` (first chat, 6:35 pm): `helper-run.ps1` now runs the helper in a loop. **Andrew has to run the setup line on the gaming PC once more** (helper-run.ps1 is written at setup). Not ruled out: the gaming PC simply went to sleep.
- **Version 92 (MERGED to main 6:22 pm Dec 11 by Andrew's clock, on his "Yes"; second chat): THE LYRICS-SITE SEARCH DROPS YOUTUBE'S EXTRAS. To confirm on the PC: the word finder's log should show 'I Remember Everything...' looked up again and "words from ...", and the app's chip for it should stop saying "Words: none".** Andrew's 6:05 pm screenshot: 'Zach Bryan - I Remember Everything (feat. Kacey Musgraves) Official Audio' playing with "Words: none". Cause: `split_title` left the track as 'I Remember Everything (feat. Kacey Musgraves) Official Audio' (it only strips "official" inside brackets and "official video"), so LRCLIB was asked for a song by that name and found nothing. Checked against the real site at 6:10 pm: asked as 'I Remember Everything' / 'Zach Bryan' it returns several records with timed lyrics, 227 s long, the video's own length (3:47). Fix: `clean_names(track, artist)` (drops '(feat. ...)', 'ft ...', 'Official Audio/Video/Visualizer', '(Audio)', '(Visualizer)', '(HD)', '(2022 Remaster)'); `candidates()` and `plain_records()` ask under the cleaned names FIRST when they differ, then as before. `split_title` itself is untouched (it also pairs songs with their karaoke versions). A song saved with status "none" whose title has such extras gets ONE more look (`cached()` returns None until `names_v` = `NAMES_V`); nothing else is redone (RETRY not bumped: that would redo every weak song at once). `PL_V` = 2, so the lyrics check looks its heard songs up again under the cleaned names; a heard song whose record shows `timed: true` there should then be redone (not automatic yet). Tested on the pretend PC with a strict stand-in site that knows a song only by its plain name: a no-words song with '(feat. Somebody Else) Official Audio' in its title was looked up again, found its words (82 lines, singing check ok); one the site doesn't have was asked once and left; a no-words song with a plain title was not asked again. 18 real-looking titles checked by eye ('Stay With Me', 'With Or Without You', 'Audio Adrenaline', 'A Bar Song (Tipsy)' are left alone). NOT tested on the real PC. Likely the same cause behind other songs with poor words (e.g. 'Chris Stapleton ft Snoop Dogg - Tennessee Whiskey', the fast way's least-sure song at 4:39 pm: the artist was sent as 'Chris Stapleton ft Snoop Dogg').**
- **Why the app's report cards hung on "Loading…" (second chat, 5:55 pm, from the first chat's 5:50 pm finding): almost certainly the same thing that kept the helper out. The karaoke PC's network was set to Public, the 5556 rule is Private/Domain only, so Windows dropped the phone's request without an answer (a silent drop is exactly an endless "Loading…"; the 4:41 pm screenshot also showed "No timed words found", which is the ticker failing on the same port). Andrew set it to Private at 5:48 pm. Since version 89 the app would say so instead of hanging. DONE in version 91 on Andrew's "Yes" at 6:02 pm (see the next line).**
- **Version 91 (merged ~6:10 pm Dec 11 by Andrew's clock, second chat): the karaoke PC's firewall rules for 5555, 5556 and 5557 now hold on ANY network setting, home network only.** apply.ps1 makes each rule again as `-Profile Any -RemoteAddress LocalSubnet` (the form that ran on the gaming PC for the helper), new rule first, old one removed after, so a failure leaves the old rule (logged as "left as it was"). It also logs the network's setting. setup-windows.ps1's 5555 rule matches. The home network is eero (192.168.4.0/22), so the ticker at 192.168.5.0, the phones and the gaming PC are all "local subnet". NOT tested: PowerShell can't be run in the sandbox; proofread only, brackets counted. **Check in `C:\ProgramData\karaoke\update.log` after the PC takes 91: three lines "firewall: '...' (port ...) allowed on any network setting, home network only" and a line "network '...' is set to ..."; then that the ticker still shows words and the app still reaches the PC.** If a rule line says "left as it was", the reason follows it. NOT changed (Andrew was only asked about the three): "Karaoke front door" (80) and "Karaoke stand-in apps" (8080) are still Private/Domain, so `http://karaoke.local/` and the stand-in would be blocked if the network flips to Public again. Same change is recommended for those two.
- **Version 90 (MERGED to main 5:52 pm Dec 11 by Andrew's clock, on his "Yes"; item 25, second chat): the PC LOOKS UP every sing-along whose words a machine heard on the lyrics site and matches its plain words word for word (`plain_one`, `voice.plain`, the app's "📖 Words a computer heard" box). It only looks: nothing that plays changes. Read the numbers, then build the fill.**
- **Version 89 (MERGED to main 5:27 pm Dec 11 by Andrew's clock, on his "Yes"; item 24, second chat; 88 was the first chat's stand-in fix): THE FAST WAY IS THE VOICE TIMING. Andrew, 4:51 pm: "we are only doing the fast way, testing is over". No test to pass any more, the slow way (voicealign.py) is a BACKUP only (failing songs the fast way couldn't fix, when nobody's singing), and no song is ever held for the slow way. Also: the app's Song report cards now come through the ticker (`/api/wf`) and can't sit on "Loading…" for ever. NEXT, Andrew's idea at 5:07 pm: use the lyrics site's PLAIN words to fill what the PC misheard (item 25, not built).**
- **Version 87 (~4:25 pm by Andrew's clock, item 23, second chat): a HELPER on the home network (the gaming PC's graphics card) can do the fast voice timing; the karaoke PC does it itself when no helper answers. Andrew runs `setup-helper.ps1` on the gaming PC once. Also: while people sing, only the next 3 songs in line are voice-timed on the karaoke PC. The settings change in 85 was measured (about 54 s a song, 3-5 s better): the chip is the limit.**
- **Version 85 (~3:30 pm by Andrew's clock, item 22; 84 was the first chat's 'dance' fix): the fast job no longer crawls at idle priority when nothing is on the TV, and the scorecard shows where its seconds go (`voice.fast.steps`). Check that first, then decide between keeping it loaded and the gaming-PC helper.**
- **Main = karaoke PC version 83 (merged ~2:50 pm Dec 11 by Andrew's clock; the first chat's afternoon times in this file run about an hour ahead of it; the PC was confirmed on 79 at 1:10 pm).** 441 songs. See items 10-21 below for today's changes; each item says how far it's been confirmed.
- **THE HELPER IS WORKING, 5:50 pm Dec 11 (first chat, read from the karaoke PC on version 89).** Cause of "did NOT answer": the karaoke PC's network was set to Public, and its firewall rule for 5556 is Private/Domain only. Andrew set it to Private at 5:48 pm; the helper called in within a minute (`voice.fast.helper`: `on` true, `name` DESKTOP-0UQJ73T, `device` cuda, `fails` 0). First 4 jobs: `steps.helper` {"n": 4, "total": 10, "start": 4, "sep": 4, "listen": 3, "device": "cuda"}, `secs_a_song` 10, against quick on the karaoke PC {"n": 137, "total": 48, "start": 7, "sep": 24, "listen": 17}. 159 done, 22 left, 0 failed. Not checked yet: whether helper results match the PC's own on the same song, and a held song's wait with the helper on. The gaming PC must be on and awake on karaoke nights; the karaoke PC does the job itself otherwise.
- **Helper set up on the gaming PC, 5:34 pm Dec 11 (Andrew's photo of `setup-helper.ps1` finishing; first chat).** Computer `DESKTOP-0UQJ73T`, card NVIDIA Quadro P620, torch 2.7.1+cu126, device cuda. Its self-test on a made-up minute of song: load 3.9 s, separate 0.4, listen 0.5, align 0.1 (about 1 s per minute of song, against roughly 12 s per minute on the karaoke PC). "Helper is running", but **"The karaoke PC did NOT answer by name"**, and at 5:34 pm the karaoke PC (version 87) shows `voice.fast.helper.on` false, `seen_ago` null: the two have not met. The karaoke PC is at **192.168.4.100** (the script's example said .90, the first chat's old mistake; corrected in the script). Andrew was told to run it again with `$env:KARAOKE_PC = "192.168.4.100"`. If that fails too: the karaoke PC's firewall rule for 5556 is Private/Domain only, so check its network isn't set to Public. Fast timing by then: 137 done, 44 left, 0 failed, quick 49 s a song over 119 songs.
- **NEW in 88 (Dec 11 5:25 pm, first chat): THE STAND-IN NEVER RAN ON THE PC, now fixed (first cause only).** `C:\ProgramData\karaoke\standin\standin.log` shows `ticker.py --standin` crashing at start 174 times up to 12:25 pm: `ImageFont.truetype(FONT_PATH)` -> "OSError: cannot open resource" (the Pi's DejaVu font path doesn't exist on Windows). So when the ticker was unplugged at midday, phones got nothing from the PC (the player's own `/api/standin` said `front` true, which only means port 80 answers). Fix in `ticker.py`: `FONT_PATH` falls back to the bundled fonts, then Windows' Arial, and `_any_font()` ends at Pillow's built-in face; `os.getuid` guarded. Tested here: starts and serves `/` and `/play` with the Pi's font path missing, with and without the `fonts` folder. STILL NOT SEEN RUNNING ON WINDOWS: the next read of `standin.log` after the ticker is off for a minute tells whether something else stops it. The stand-in is Music only (karaoke / jukebox + the guest page's Music part); trivia and the rest are hidden in it.
- **One hour of the PC working by itself, read at 4:39 pm Dec 11 (first chat's check-in; Andrew away since 3:38 pm). PC is on version 87 (`voice.fast.helper` present: `on` false, no helper has called in).**
  Fast timing 3:38 pm -> 4:39 pm: `done` 24 -> 76, `left` 156 -> 105, `failed` 0, `off` empty, `secs_a_song` 53. That is 52 songs in 61 minutes, about 70 s a song by the clock (the nightly review shares the PC: `looked` 16 -> 51, `better` 27, `same` 24).
  Put to use: `used` {"lines": 24, "fill": 23, "": 17} (was lines 1, fill 10): 47 songs now play with fast timing, 17 results were not good enough to use. `fixable` 104 -> 82.
  `steps`: gentle n 18, total 59 (start 7, sep 29, listen 22); quick n 58, total 53 (start 7, sep 26, listen 20), `set` all true.
  Accuracy: vs label captions 69% of lines within 0.4 s over 41 songs / 2,014 lines (median 0.19 s); same 11 songs, fast 67% vs slow 61%. Least sure: Act-a-Fool 0, Tennessee Whiskey (Stapleton ft Snoop Dogg) 0.175, Ring of Fire 0.342.
  Report cards (`status?grades=1`): 444 songs; B 206, C 112, D 103, F 23 (no A); acceptable 206; sing-alongs 98 of 198 OK, karaoke versions 108 of 246 OK. No 3:38 pm grade count was taken, so no before/after on grades.
- **Fast voice timing on the PC, THIRD reading, 4:12 pm Dec 11 (first chat). Still nothing new installed: PC `version.txt` 86 (dated 3:34 pm), main at 86, no commit to the code since 3:29 pm. If a change was meant to be measured here, it has not been pushed.**
  `voice.fast`: `done` 60, `left` 121, `failed` 0, `off` "" (empty), `secs_a_song` 54, `trusted` true, `used` {"lines": 12, "fill": 23, "": 13}, running "Chris Stapleton ft Snoop Dogg - Tennessee Whiskey (Official Music Video)---vmbktbYspSs.mp4".
  `voice.fast.steps`, whole block:
  `{"gentle": {"n": 18, "total": 59, "start": 7, "sep": 29, "listen": 22}, "quick": {"n": 42, "total": 54, "start": 7, "sep": 26, "listen": 20, "set": {"cpu": true, "mem": true, "qos": true, "io": true}}}`
  Newest result, `Nickelback_-_How_You_Remind_Me_OFFICIAL_VIDEO_---Aiay8I5IPB8.mp4.fast.json` (written 4:10 pm; log: "worked out in 53 s"):
  `"mode": {"pri": "below", "threads": 4, "set": {"cpu": true, "mem": true, "qos": true, "io": true}}`,
  `"secs": {"torch": 3.9, "load": 1.4, "decode": 0.9, "separate": 25.6, "listen": 17.0, "align": 2.6}` (sum 51.4), `how` "free", `heard` 0.526, `sure` 0.967.
  Three readings in a row (3:54, 4:05, 4:12): quick total 56, 53, 54. It has settled at about 54 s a song.
- **Fast voice timing on the PC, read AGAIN at 4:05 pm Dec 11 (first chat). Nothing new was installed between the two readings: PC still on version 86, files dated 3:34 pm, main still at 86.**
  `voice.fast`: `done` 53, `left` 127, `failed` 0, `off` "" (empty), `secs_a_song` 53, `trusted` true, `used` {"lines": 9, "fill": 23, "": 9}, running "Dolly Parton - Jolene [Official Music Video]---5m71Jbi7NkU.mp4".
  `voice.fast.steps`, whole block:
  `{"gentle": {"n": 18, "total": 59, "start": 7, "sep": 29, "listen": 22}, "quick": {"n": 35, "total": 53, "start": 7, "sep": 26, "listen": 20, "set": {"cpu": true, "mem": true, "qos": true, "io": true}}}`
  Newest result, `Kid_Rock_-_All_Summer_Long_Official_Music_Video_---aSkFygPCTwE.mp4.fast.json` (written 4:05 pm):
  `"mode": {"pri": "below", "threads": 4, "set": {"cpu": true, "mem": true, "qos": true, "io": true}}`,
  `"secs": {"torch": 4.6, "load": 1.6, "decode": 0.8, "separate": 25.6, "listen": 16.8, "align": 2.6}` (sum 52.0), `how` "free", `heard` 0.478, `sure` 0.707.
  Reading: quick is now 6 s a song quicker than gentle over 35 songs (53 vs 59; it was 56 at 3:54 with 23 songs). `pri` still "below", 4 threads.
- **Fast voice timing on the PC, read at 3:54 pm Dec 11 (first chat, from `status?voice=1` and the result files).** PC on version 86 (files dated 3:34 pm).
  `voice.fast`: `done` 41, `left` 139, `failed` 0, `off` "" (empty), `secs_a_song` 56, `trusted` true, `used` {"lines": 1, "fill": 22, "": 7}, running "Heartbreak Boots---hact5fyI6DE.mp4".
  `voice.fast.steps`, whole block:
  `{"gentle": {"n": 18, "total": 59, "start": 7, "sep": 29, "listen": 22}, "quick": {"n": 23, "total": 56, "start": 7, "sep": 28, "listen": 21, "set": {"cpu": true, "mem": true, "qos": true, "io": true}}}`
  (at 3:38 pm, with only 6 quick songs: quick total 69, start 8, sep 35, listen 26.)
  One recent result, `Zach_Top_-_Sounds_Like_The_Radio_Official_Music_Video_---cOKHBwNPQKo.mp4.fast.json` (written 3:53 pm):
  `"mode": {"pri": "below", "threads": 4, "set": {"cpu": true, "mem": true, "qos": true, "io": true}}`,
  `"secs": {"torch": 4.1, "load": 1.3, "decode": 0.7, "separate": 24.0, "listen": 15.4, "align": 2.3}` (sum 47.8), `how` "free", `heard` 0.56, `sure` 1.0.
  The one before it (Carly Pearce & Riley Green "If I Don't Leave I'm Gonna Stay", 3:53 pm) has the same `mode` and `secs` torch 4.3, load 1.3, decode 0.7, separate 24.0, listen 15.8, align 2.3.
  Reading: quick mode's settings all took (`set` all true) but it is only about 3 s a song quicker than gentle (56 vs 59); `pri` still says "below" with 4 threads in quick mode. About 85% of a song's time is separate + listen.
- **Andrew's ask, 3:35 pm, for whoever owns the voice code (NOT built): be mindful of the mini PC when the line is long.** With, say, 15 songs in line, don't voice-time all 15 during the night: only the next 2-3 that still need it (songs already done cost nothing), in play order with failing ones first, moving the window along as songs finish. The rest wait for when nobody is singing. Today every picked song is appended to `VA_FIRST` as soon as its words are in (`want_voice`), whatever its place in line.
- **NEW in 86 (Dec 11 3:30 pm, first chat; the other chat took 85 for fast-timing speed): "Wrong version" for the owner (Andrew: admin only, guests keep the automatic pick).** Main app, Music tab: 🔁 on every song in line and "🔁 Wrong version of this song" under the one playing. It lists the other uploads of that song (`barkaoke.py` `alts()`, GET `/api/alts?id=`); the one tapped takes the song's place (`swap()`, POST `/api/control` `do: swap`; a playing song is stopped and the new one goes to the front of the line). Remembered in `tries.json`: `_chosen` (score 20 in every search, wins the guest page's one-tap pick, never retired or purged) and `_wrong` (+ `_retired`: never offered, fetched or picked again; file moved to `retired`, not deleted). Ticker side: `PiKaraoke.alts()`, actions `pk_alts` / `pk_swap`, `now.id` in the status. Tested: the player's swap logic on a made-up library with a stand-in YouTube (in line, playing, change of mind, refusals). NOT tested: the buttons in the app on a phone, the real PC, moving a file the TV still has open on Windows (caught and logged; the copy is skipped by search either way).
- **NEW in 84 (Dec 11 3:15 pm, first chat): songs with "dance" in the name can be found again.** Guest page said "Couldn't find I Wanna Dance with Somebody" because `NEVER_RECORD` in `barkaoke.py` threw out every sing-along title containing the word "dance" (meant for dance videos). Now only "dance video / version / cover / practice / challenge / tutorial / choreography", and `never(title, q)` lets a banned word through when it is part of the song asked for ("Ignition (Remix)", "Tribute"). Tested on 10 titles in the cloud; not yet confirmed on the PC. The two library checks without a search (`purge_junk`, `/api/ready`) still use the plain rule. Andrew's idea, NOT built: first time a song is picked, show the versions, the choice is saved as that song's version until he says it's wrong.
- **First live test of fast voice timing, Dec 11 3:16-3:25 pm (Andrew queued 4 sing-alongs at once; first chat watched).** No failures. Whitney Houston 'I Wanna Dance with Somebody' played on caption words before any voice timing; Andrew: 'pretty good'. Two things for whoever owns the voice code: (1) fast timing did not start on the picked songs for about 3 minutes (picked 3:16-3:18, first job 3:19) because it gives way to first words, and the word finder was reading every song's karaoke twin; (2) it then started on Zombie (third in line, check 'ok') ahead of Dreams (next up, karaoke-version words judged 'off'). Picked songs should go in play order, failing ones first. By 3:13 pm it had put its timing to use on 4 library songs (fill).
- **NEW in 83: fast voice timing (item 21).** About 17 s a song on a 2-core cloud machine instead of ~320 s on the PC, 95% of lines within 0.4 s on 20 real test songs. It tests itself on the PC first and only then changes what plays. **SEEN ON THE PC Dec 11 3:05 pm (checked from the first chat): v83 installed 2:59 pm, no failures, 42-77 s a song (about 60; not the 17 s of the cloud machine, still 5x quicker than the slow way's 322 s). Passed its own test at 3:04 pm: 61% of lines within 0.4 s of the label's captions vs 53% for the slow way on the same 5 songs / 216 lines (bar is 60%, so it passed narrowly: 'Whiskey Glasses' scores 7% for BOTH ways with a steady 0.86 s gap, which looks like that video's captions being late, not the timing). Fast and slow agree with each other on 82-98% of lines. Nothing put to use yet at that moment (`used` all 0). Still to do: Andrew's ear; why 60 s not 17 s on the PC.** **Plan agreed with Andrew 3:08 pm: stay on the PC, RunPod stays parked. Step 1 (other chat): time each step of a fast job on the karaoke PC (start-up/model loading vs taking the music away vs listening) and close the gap; if loading is the cost, keep the models loaded between songs. Step 2, only if the listening itself is the slow part: Andrew has a gaming PC with an NVIDIA card on the same network; a small helper there takes the audio over the LAN and returns the timing, and the karaoke PC does the job itself whenever the gaming PC is off. Card model and memory not asked yet; nothing built.** First check: `http://localhost:5556/status?voice=1` -> `voice.fast` (`off`, `done`, `secs_a_song`, `same_songs`, `trusted`, `why`).
- **Merged this morning (7:35-7:45 am), NOT yet confirmed on the real hardware:**
  1. Voice timing switched on for sing-alongs (v69). Details: "VOICE TIMING SWITCHED ON" section below.
  2. Karaoke version picker rejects ukulele / piano / key-changed uploads unless asked for.
  3. Guest page: "Words checked" in search results and "Ready now" marks on every song list (v70).
  4. Removing a song from the Basement Top 10 fixed (ticker).
- **First thing to do in a new chat** (the session must be linked to the karaoke PC; built-in browser, localhost only):
  - `http://localhost:5555/api/info` -> `version` should be 70.
  - `http://localhost:5556/status?voice=1` -> `voice.on` true, `voice.used` (lines / fill counts) climbing, `voice.running`.
  - `http://localhost:5555/api/ready` -> the map the guest page's marks come from (1 = words checked).
  - Stage `C:\ProgramData\karaoke\wordfinder.log` (read-only folder grant) and look for "voice timing put to use"
    lines and any errors after the update. A check was scheduled for 7:55 am in the old chat; its result may not be here.
- **Waiting on Andrew:** try removing the bad Top 10 song again; try "Jukebox on the PC" (Spotify is installed and
  signed in on the PC as of 7:30 am, untested; if music plays on another computer, pick the PC by name in
  `SPOTIFY.device_for`); play 5-6 sing-alongs and say which feel off.
- **Known limits:** voice timing ~5.5 min a song, ~180 sing-alongs left (runs any time nothing is playing, not just
  at night); on-the-fly requests still use the fast method and are upgraded later; nothing voice-timed has been
  judged by ear yet.
- **Ideas offered, none built** (Andrew hasn't picked): "up next" singer on the ticker; party favorites first in the
  overnight queue; duet colors; countdown dots before a line; applause meter + leaderboard; guest thumbs-down for
  "words were off"; key/tempo buttons; game-aware music dip on a score; morning recap; theme nights.
- **How we work (changed Dec 11, 10:20 am):** Andrew said "update everything, don't ask, just inform". So: push to a
  `claude/...` branch, merge it into main yourself, then TELL him what changed and what version. If the merge gets
  blocked by the permission system, say so and ask once. Bump `karaoke-pc/pc-version.txt` for any PC change. Tell Andrew what changed, plainly. Always
  update this file. `TASK-voice-timing.md` is the brief for an extra-effort pass (remind him to switch effort first).

## The setup
- **Ticker** (Pi 4, 5 LED panels, 192.168.5.0 / ticker.local): `ticker.py`, phone app `index.html` (Home / Ticker / Music / Setup), guest page `play.html` (ticker.local/play). Pulls GitHub every 2 minutes on its own.
- **Karaoke PC** (wo-we P7, Windows 11, karaoke.local): `karaoke-pc/barkaoke.py` (player :5555, TV page `tv.html`) and `karaoke-pc/wordfinder.py` (words + report cards :5556). Updates when `karaoke-pc/pc-version.txt` changes (checks every 15 min), or right away in admin PowerShell:
  `Set-ExecutionPolicy -Scope Process Bypass -Force; irm https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc/apply.ps1 | iex`
  The TV shows the installed version in its bottom-right corner.
- **PC version on main: 70.** The PC was on 68 at 6:50 am Dec 11; 69 and 70 not confirmed yet.

## Done Dec 10-11 (all pushed)
- Sing along picks: official music video, then album version (YouTube "Topic"), then the artist's own uploads. Stranger, lyric and stock-footage uploads rejected; junk already downloaded moved to `songs\retired` every 10 min.
- Guest page: tap twice to confirm (no pop-ups); results show which version and who posted it; reloads itself when the ticker has a newer page; moving progress bar for songs getting ready.
- TV: countdown ring while words line up; score crawl at the bottom while the LEDs show karaoke words, matching the bar ticker's games plus close/OT/upset and finals; version label.
- One tap: Game day / Live / Chill take the LEDs back from karaoke words (PC keeps playing); Karaoke PC puts them back.
- Phone app Music tab: "Basement Top 10: remove songs" (hidden, not deleted).
- Word finder: sing-alongs checked against the music video's own singing (one overall shift: moved if off, graded C "not checked" if unclear). Before, sing-alongs were graded on their karaoke twin, which is how "Zach Bryan - Plastic Cigarette" played way off while graded A.

- v57: sing-alongs use the music video's own YouTube captions first (label captions as they are; auto captions to place the real lyrics), karaoke-version timing only when there are none. Not yet tested on a real video. Caption-timed songs have no measured color fill.

## Dec 11 (later): branch `claude/easier-app-and-song-review`, PC version 58 -- NOT on main yet
Andrew has to say go before it's merged (merging is what puts it on the ticker and the karaoke PC).

**Word finder (`wordfinder.py`)**
- One shift for a whole song was the weak spot. New `shift_map` / `apply_shift`: follows a steady drift (karaoke
  re-recordings run a touch fast or slow) and jumps (a video adds a scene or cuts a part).
- Karaoke versions, guest waiting: after the first lines agree, 3 short spot checks spread over the rest of the song
  (`spot_checks`). Overnight: whole song, every line. `check.cover` / `check.parts` = how much of the song was checked.
- Sing-alongs (`video_words`): every way of placing the words (captions, karaoke version, listening, lyrics site) is
  checked against the video's own singing part by part, every 30 s (`vocal_parts`); parts that are off get moved
  (`move_parts`). Guest waiting: first one that checks out. Overnight: all tried, best kept. Grade A only when the
  parts say so; "off" = D.
- `ends`: how long each line is sung (from the singing), so the TV's blue fill finishes with the singer.
- Overnight review (`careful_one`, `REVIEW_V`): every song once, worst first; tally in `review.json`, shown in the
  Music tab's report cards. Sing-alongs that still fail get another video fetched (up to 3), better one kept.
- Listening (Vosk, `from_listening`): overnight only, own process, only when nothing else checked out.
  **Never run with the real listener** (model can't be downloaded in the cloud sandbox); plumbing tested with a stand-in.

**Player (`barkaoke.py`)**: guests' downloads have their own lane (never wait behind a background download).
**TV (`tv.html`)**: fill length from `ends`, else the song's own pace.
**Phone app (`index.html`)**: icon tabs; Home music tiles = Music tab's three + No music; the row editor is on Home
under the Screen picture (same one as the Ticker tab), "Scrolling" folded into "Everything" with its on/off tiles
inside; settings sections open from big rows; report cards show the overnight review.

**Tested only on made-up songs** (scratch tests, not in the repo): drifting / cut karaoke videos, synthetic singing.
Old code on the drifting test video: 2.4 s off by the end, graded A. New: 0.1 s. Real videos: not tested.
First night after merging, the PC re-reviews the whole library (hours); check `:5556/status?grades=1`.

## Dec 11, 1:15 am: voice timing in SHADOW mode (PC version 59)
Andrew wants sing-along timing close to bulletproof with no phone fiddling during karaoke. Plan agreed: quick method
on the spot (seconds), best method overnight.
- `karaoke-pc/voicealign.py` (own program): Demucs takes the music away, wav2vec2 listens to the singer 50x a second,
  the lyrics are laid over that letter by letter (CTC forced alignment, plain numpy). Per line: start, end, each
  word's time, and "conf" = share of letters heard. Two tries (no hints / within 20 s of the rough timing), the
  better-heard one wins.
- `wordfinder.py` `voice_one()`: overnight, after the review, one sing-along at a time, stops at once for a guest.
  Saves the full result in `words-cache/voice/` and a summary in the song's cache (`va`). **Changes nothing that
  plays.** Scorecard: `:5556/status?voice=1` and the Music tab's report cards. The number that matters:
  "vs_captions" (voice timing against captions a person timed) next to "now_vs_captions" (today's way, same songs).
- Install: `apply.ps1` pip-installs torch 2.5.1 (CPU), torchaudio, demucs 4.0.1, transformers 4.46.3 (about 1.5 GB);
  models download on first use into `C:\ProgramData\karaoke\models`.
- **Never run with the real models** (cloud sandbox can't download them). Tested here: the fitting math on made-up
  listener output, and the plumbing with a stand-in. First things to check on the PC: update.log shows
  "voice timing: installed", then `/status?voice=1` after a night: `off` empty, `secs_a_song`, the two scores.
- Not built yet: using it (switch-over, word-by-word fill from `words`), the "ready / karaoke only" gate on the
  guest page, a conf threshold (needs the real numbers first).
- Also: the lyrics record whose length matches the video is used (`len_diff` saved; >12 s off and not proven = not
  good to go, so another video gets fetched). Favorites to pre-build: 185 songs, 10 styles (added 80s, 2000s, more
  early rap), 45 a batch.

## Dec 11, 1:35 am: first look at the real karaoke PC (PC version 60)
This chat got linked to the karaoke PC (device name `karaoke`): built-in browser reaches `localhost:5555` / `:5556`,
and `C:\ProgramData\karaoke` is readable (logs, cache). No shell on the PC from the cloud session.
- v59 installed 01:23-01:30; torch 2.5.1+cpu, demucs 4.0.1, transformers 4.46.3 are in site-packages.
- Library: 317 songs (193 karaoke, 124 sing-along). Of the karaoke versions timed so far: 65 timed, 30 read off the
  screen, 18 errors. Of the sing-alongs: 44 placed and checked, 44 lyrics-site timing as is.
- **Real bugs found in wordfinder.log and fixed in v60:**
  1. The careful (overnight) read of a karaoke version ran past the end of the video; ffmpeg errors there, and the
     whole song failed (38 times in the log; the cause of the 18 "error" songs and of reviews that never finished).
  2. `settle:` crashed on every song (`None in "ABCDF"`), so the better of two uploads was never kept.
  3. `better:` timed out after 4 s (the player's search takes longer), so replacement uploads were never fetched.
  4. Windows OCR lost its test 0 of 3 though it matched Tesseract's timing and was about 2x faster on 2 of 3: it
     was judged against a saved timing that has since changed. Now judged against Tesseract on the same video.
  `RETRY` 5: weak and failed songs get redone.
- Wrong videos seen in the library (the picker needs work): a live Kacey Musgraves cover, a Luke Combs stadium
  recording, "Unofficial Music Video" uploads, a KPop dance cover, drone footage, a "Kids Songs" upload.
- Voice timing had not started yet (it runs after the review).

- **v61: label captions were being thrown away.** yt-dlp saved the label's own captions as `.vtt` for about 10 of
  the 76 videos checked (json3 only came for YouTube's automatic ones); the code only read json3 and wrote `.none`.
  `vtt_cues()` reads them now (music-note cues = lyrics; talking and sound effects dropped). Seen on the PC:
  Parker McCollum "What Kinda Man" (first sung line at 80.9 s after a skit), "Burn It Down" (a known problem song).
  Captions on the PC's sing-alongs: about 11 label-made, 33 automatic, 32 none. `REVIEW_V` 3.

- **v62: picker.** `barkaoke.py` `not_the_record()` (concert, TV performance, cover, unofficial/fan video, dance,
  drone, kids, acoustic, dated uploads) = never a sing along; `trusted_channel()` (artist's own, label, VEVO, Topic)
  is required for songs fetched ahead of time and for replacement videos. `purge_junk` retires what's already in the
  library by title (moved to `retired`, not deleted); the next prep batch fetches a proper one. Guests still see
  untrusted results, ranked lower. App: the Simple/Everything card is now a small icon by the refresh button.

- **v63 (Andrew's order for sing alongs), `rank()` in `barkaoke.py`:** 1. VEVO (12)  2. official video on the
  artist's/label's own channel (9), their official audio / album upload (7), a stranger's "official video" (5)
  3. concert / live / TV performance (3)  4. acoustic (2)  5. cover (1) (v64: covers moved to the bottom). When the search ends with "live", "concert"
  or "cover", or contains "acoustic", that kind goes first (13). `NEVER_RECORD` (-10): unofficial/fan, dance, drone,
  kids, remix/sped-up. Only VEVO / own-channel uploads are fetched ahead of time or auto-picked as the other
  version. New downloads are marked `auto` (fetched ahead) or not (a guest's pick); guests' picks are never retired.

## Dec 11, 2 am: first real results on the karaoke PC, and the overnight watch (PC version 65)
Andrew asked Claude to watch tonight's run, change what's needed, say what was done and keep this file current.
This chat is linked to the PC: status pages via the built-in browser (`localhost:5555/api/info`,
`localhost:5556/status?grades=1`, `/redo?file=`, `/voice?file=`), log via staging `C:\ProgramData\karaoke\wordfinder.log`.

**Seen on real songs (v64):**
- Real YouTube search, "parker mccollum burn it down": official video first, artist's official audio second, live
  and acoustic versions at the bottom. Order works.
- Drift is real: "Last Night" karaoke version changes 1.84 s along the song, "Lean On" 2.16 s, "I'm Gonna Love You"
  0.9 s. The old single shift would have been that far off by the end.
- Replacement uploads now get fetched (the `better:` fix) and the review finishes whole songs (the past-the-end fix).
- The singing check hears real singers much less clearly than test sound (matches about 0.3-0.4, not 0.6-0.8).
  It moved parts of Burn It Down's label captions, which it has no business doing.
- "What Kinda Man" (80 s skit): captions 6 of 7 parts agree; karaoke-version transfer and lyrics-site timing both
  fail on it. Listening (Vosk) runs but hears too little (26 and 58 words).
- Library went 317 -> 303: junk videos retired, and `settle` (working for the first time) retired karaoke versions,
  some of them wrongly (see fixes). Retired files are in `karaoke-songs\retired`, nothing is deleted.

**Fixed in v65:**
- Label captions are never moved by the singing check (second opinion only; grade B, A when the check agrees).
- Moving a part of a song now needs strong evidence (match >= 0.3 and 0.1 better than where the words are).
- Grading: words read off the screen are C/B (D/C under 12 lines), not B/B. `settle` only retires a version that is
  a whole grade worse than one that is itself good; a missing fill no longer decides it.
- The artist's own channel counts as trusted when its name is in the search (not just the title).
- `/voice?file=<video file>`: work out that song's voice timing next (for testing by hand).

## Dec 11, 3:35 am: FIRST REAL VOICE TIMING SCORES (PC version 66)
Run by hand on the karaoke PC (`/voice?file=`), two Parker McCollum official videos, scored against the label's own
captions (a person's timing). The lyrics given to it were the caption text.

| Song | Lines | Within 0.4 s of the captions | Within 1 s | Typical miss | Worst | Time on this PC |
|---|---|---|---|---|---|---|
| What Kinda Man (80 s skit first) | 46 | 43 (93%) | 45 | 0.13 s | 1.1 s | 528 s (first run, models downloading) |
| Burn It Down | 42 | 35 (83%) | 41 | 0.30 s | 1.2 s | 374 s (286 separating, 82 listening, 1 fitting) |

- Voice timing lands 0.12 to 0.27 s AFTER the caption on the typical line: captions come up just before the line
  is sung, so voice timing is probably the closer of the two to the singing itself.
- Burn It Down was placed with no hints at all (`how: free`).
- `conf` (letters heard) by bucket, 88 lines: 0.7+: 32 lines, all within 0.6 s. 0.5-0.7: 39 of 40. 0.3-0.5: 12 of 14.
  Under 0.3: 2 lines, both fine. So far low conf does not mean wrong; the two 1 s misses had conf 0.40 and 0.62.
- Cost: 6 to 9 minutes a song, nearly all of it Demucs. 113 sing-alongs = roughly 12 to 17 hours. Too slow for one
  night; fine over a few, and tomorrow's task should look at a faster separation setting.
- Only two songs, one artist, clean country vocals. Eight more label-captioned videos are queued by hand tonight.

v66: the singing check's whole-song move needs a solid match (>= 0.25; "Lean On" was moved 19 s on 0.17);
`shift_map` gives up when it sees more than 3 jumps ("Spin You Around" reported 12).

- **v67 (4:05 am):** a retired upload was being fetched again as the "next best" (21 replacement fetches in half an
  hour, e.g. "Last Night" u-AR6JBjj3M retired at 1:51 and back by 3:57). `retire()` now remembers it in `tries.json`
  under `_retired` and nothing fetches it automatically again. Voice timing tests asked for by hand now run before
  the queue (the 4 am prep batch would have kept them waiting for hours). Eight more label-captioned videos queued.
  Seen but not fixed: the karaoke-version picker takes odd uploads as replacements ("Ukulele Karaoke", "Stripped
  Version", "with backing vocals"); it needs the same kind of rules the sing-along picker got.

## Dec 11, 5:30 am: voice timing on TEN real songs (PC version 68)
All ten official videos with label captions, run by hand overnight, scored line by line against the captions.
Where the line counts differ the lines in use weren't the captions, and each voice line was scored against the
nearest caption, which makes those rows rougher (marked *).

| Song | Lines | Within 0.4 s | Within 1 s | Typical miss | Worst | Secs |
|---|---|---|---|---|---|---|
| Parker McCollum, What Kinda Man | 46 | 93% | 45 | 0.13 | 1.1 | 523 |
| Koe Wetzel, Good Die Young | 29 | 93% | 27 | 0.16 | 18.6 | 287 |
| Kacey Musgraves, Mexico Honey * | 41 | 87% | 41 | 0.22 | 0.8 | 365 |
| Parker McCollum, Burn It Down | 42 | 83% | 41 | 0.30 | 1.2 | 369 |
| Kacey Musgraves, Dry Spell * | 35 | 77% | 32 | 0.18 | 4.9 | 388 |
| Post Malone / Blake Shelton, Pour Me A Drink | 57 | 73% | 55 | 0.18 | 1.5 | 289 |
| Post Malone / Luke Combs, Guy For That | 37 | 67% | 27 | 0.26 | 34.8 | 288 |
| Carly Pearce / Riley Green, If I Don't Leave * | 34 | 61% | 32 | 0.32 | 1.2 | 320 |
| Kane Brown, Woman * | 51 | 60% | 32 | 0.13 | 2.7 | 316 |
| Thomas Rhett, After All The Bars Are Closed | 66 | 59% | 51 | 0.32 | 3.7 | 302 |
| **All ten** | **438** | **74%** | **87%** | 0.13 to 0.32 | | about 320 a song |

What it shows:
- When it's right it's very right (typical miss a fifth of a second), and it's right for most lines of every song.
- **It fails in clumps, at the start and the end.** "Guy For That": the first lines were put 15 to 35 s early (on
  the video's talking intro) and the repeated closing line ("Ain't got a guy for that", six times) 4 to 21 s late.
  "Good Die Young": first line 18.6 s early, last line 14.6 s late. Repeated lines and non-song speech are the
  weak spots: the fit is free to slide a repeated line onto any of its repeats.
- **`conf` is only a weak warning.** Under 0.3: 40% of lines within 0.6 s. 0.3-0.5: 77%. 0.5-0.7: 87%. 0.7+: 85%.
  Several of the worst misses had conf 0.6 to 0.9. A conf cut-off alone will not catch the clumps.
- The clumps are far from any sane timing (15 to 35 s), so a cross-check against the rough timing already in use
  (captions, lyrics site) should catch them: keep voice timing where the two agree within a few seconds, and where
  they don't, fit that stretch again held near the rough timing. That is the first thing to try tomorrow.
- About 5.5 minutes a song once the models are on the PC. 113 sing-alongs = about 10 hours.

v68: the simple singing check said "off" for 90 of 123 sing-alongs overnight, including songs where label captions
and voice timing agree to a fifth of a second. It can't be trusted to fail a song by itself: "off" now needs most
of the song clearly elsewhere on strong matches; otherwise the song is "unclear" (not checked, grade C).

## Dec 11, 6:50 am: where the night ended (PC version 68, no errors in the log since 4:08)
- Library 415 songs (225 karaoke, 190 sing-along) after the 4 am batch. Graded 408: B 180, C 110, D 90, F 28.
  Good to go: karaoke 108 of 220, sing-along 51 of 188. Reviewed start to finish so far: 67 (20 improved); 218 left.
  39 weaker copies swapped out (in `karaoke-songs\retired`).
- The PC's own scorecard (`status?voice=1`), 10 songs: voice timing vs label captions 77% of 403 lines within
  0.4 s, typical miss 0.23 s. **On the 4 of those songs whose words in use were NOT the captions, today's way was
  within 0.4 s on only 29% of 130 lines, typical miss 5 s.** Voice timing is far better than today's way wherever
  there are no label captions to lean on. 326 s a song. 180 sing-alongs still to do (it only runs after the review).
- The overnight watch ended here; no check is scheduled.

## Dec 11, 7:30 am: VOICE TIMING SWITCHED ON (PC version 69) -- branch `claude/voice-timing-on`

Andrew asked to "fix all" the open items from the morning summary. What changed:

**1. Voice timing is now used, not just scored** (`wordfinder.py`: `voice_merge`, `voice_fills`, `voice_apply`, `label_caps`, `voice_on`).
- The weak spot was clumps: lines at the very start/end landing 15-35 s out (talking intro, a closing line repeated).
  Fix = `voice_merge`: the timing already in use may sit in the wrong place, but the gaps between its lines are right.
  Any voice line that breaks from its neighbors by more than 1.5 s is put back where the neighbors say. One clearly
  heard line alone between two good ones is kept (there the rough timing is what's off).
- Scored on the real overnight results (6 songs whose label captions line up 1:1, 277 lines): raw voice 76% within
  0.4 s / 89% within 1 s, worst line 34.8 s. After the fix, worked from a deliberately bad starting timing (7 s late,
  jittery): 76% / 92%, worst line 3.8 s. Worked from good timing: 82% / 96%, worst 1.5 s.
- What it does per sing-along (`voice_apply`):
  - words timed by the label's own captions: line times stay (a person set them); voice adds the word-by-word blue
    fill; if voice agrees on 85%+ of lines the song is graded A (two independent checks agree).
  - every other sing-along: lines move to the voice timing (0.15 s early, `voice_lead`, like captions), fill and line
    ends come with it, `via` becomes "voice", graded A when 85%+ of lines were kept, B otherwise. The old lines are
    kept in `lines_before_voice`.
  - not used when under 70% of lines kept or the singing was heard poorly (`VOICE_OK`); those go to the old review.
- Songs already worked out overnight are put to use from their saved results at once (no 5-minute rerun). If the words
  were redone since, the song is worked out again.
- Order of work when nobody's singing: the review (karaoke versions) and voice timing (sing-alongs) now take turns;
  sing-alongs that aren't good enough go first, label-caption ones last. The old review skips a sing-along until voice
  timing has had its go. `cached()` no longer retries a voice-timed song.
- Switch: `"voice_use": false` in wordfinder.json turns it back to score-only. `voicealign.py` also saves the losing
  try's times (`alt`) for later study.
- On-the-fly songs are unchanged: the fast way first (seconds), voice timing upgrades them later while idle.
- Tested on copies of the PC's real cache files end to end (9 of 10 put to use: 3 fully, 6 fill; the 10th had its
  words redone and gets worked out again). NOT yet confirmed by ear -- still needs Andrew to play a few.

**2. Karaoke version picker** (`barkaoke.py` `ODD_KARAOKE`): ukulele / piano / acoustic / stripped / lower-higher key /
guide melody / slowed / nightcore uploads lose 6 points unless the search asks for that ("Piano Man" is fine).

**3. Guest page**: songs already on the PC show "Words checked" or "Words still being checked" in search results
(word finder `/ok` -> player `WORDS_OK` -> `words` on search results -> ticker passes it -> `play.html` `verTag`).

**4. App**: the Voice timing box now says how many sing-alongs it's in use on.

**5. Removing a song from the Basement Top 10 now works** (`ticker.py` `Plays.hide`, `Plays.same`). Two bugs: songs
played on the karaoke PC are keyed "pk:..." and the remove code cut the key at the last colon, so they were never
found; and the same song is often counted under several keys (Spotify's copy, the PC's copy, a remaster), so hiding
one let its twin move up into the same spot. Remove now hides every copy of that song (same title + first artist).

**6. "Ready now" marks on the guest page's song lists (PC version 70, branch `claude/ready-labels`).** Every list
(Basement Top 10, USA Top 100, genres...) shows "Ready now · words checked" or "On the PC · words still being checked"
under a song, for the kind the guest has picked (Sing along / Karaoke). No mark = not on the PC yet.
Path: player `/api/ready` ({kind: {squeezed song name: 1/0}}) -> ticker `/api/songs?ready=1` (`PIKARAOKE.ready_songs`,
cached a minute) -> `play.html` `readyLoad` / `readyMark` (matches title + first artist inside the PC's file name).

**7. Songs no lyrics site has: YouTube's automatic captions become the words (PC version 71, branch
`claude/captions-as-words`).** Before, automatic captions were only used to TIME lyrics we already had; with no lyrics
the song got nothing (grade F). Now `from_captions` -> `heard_lines` turns the captions themselves into lines
(refused when it's just a few scattered words), marked `words_from: "heard"`, words graded C at best (a machine heard
them: expect some wrong words, lines broken mid-phrase). Voice timing then sets the timing and fill as for any song.
Tested on two real caption files from the PC (41 and 42 lines).
v71 is merged (8:20 am).

**8. Songs with no words AND no captions: the PC writes the words down itself (PC version 72, branch
`claude/hear-the-words`). BUILT BUT NEVER RUN FOR REAL -- first real run is on the PC.**
- `voicealign.py --hear video out.json models`: Demucs isolates the voice -> Whisper (`openai/whisper-small` through
  the transformers already installed; ~1 GB download the first time, no new pip package) writes the lines ->
  `tidy_heard` drops "[Music]", "thanks for watching", a line repeated 4+ times -> the usual voice timing places
  every word. Output `heard_lines` + `lines`.
- `wordfinder.py` `hear_one` (idle only, after the review and voice timing in the worker's turn): any sing-along
  whose saved words are status "none". `heard_result` keeps only lines whose letters were really heard (conf >= 0.2),
  needs 8+ lines / 40+ words / half of what Whisper wrote; saves as via "voice", `words_from: "heard"` (words grade C),
  result file `words-cache/voice/<name>.heard.json`. A failure is remembered (`hear_v`, `hear_error`), song stays as is.
  Off switch: `"hear": false` in wordfinder.json.
- Tested here: the cleanup, result handling, grading, and the safe "not installed" path. NOT tested: Whisper itself
  (model can't be downloaded in the cloud workspace). CHECK ON THE PC: log lines "written down from the singing" /
  "tried to write the words down"; first test case is Ashley Wineland "Heartbreak Boots" (`EYJIZVvsP4w`). If the
  pipeline call errors, the error text is in `hear_error` in that song's cache JSON and in the log.

**9. "Update Karaoke" button on the PC's desktop (PC version 73, branch `claude/update-button`).** `apply.ps1` saves
`C:\ProgramData\karaoke\update-now.ps1` and makes `C:\Users\Public\Desktop\Update Karaoke.lnk` (runs as admin: one
"Yes" on the Windows prompt). It shows installed vs latest version, starts the "Karaoke PC sync" task if they differ,
waits for it, then shows player version / songs / free space and what the word finder is doing. To pin it: right-click
-> Show more options -> Pin to taskbar. NOT tested on Windows (written and syntax-read only; no PowerShell here).

**10. FIRST REAL RUN of writing words down (item 8): it works.** Dec 11, 9:58 am, PC on v74, Ashley Wineland
"Heartbreak Boots": 47 lines, 98% of what was heard kept, 682 s including the one-time model download. The words read
as real lyrics ("And take off your heartbreak boots", "Hey, I've seen your car before"), with ordinary mishearings
("trouble with the capital city" for "capital T"). Two cleanup flaws seen and fixed in v75 (branch
`claude/heard-cleanup`): long pieces weren't cut into lines (15+ words on one line) -> `cut_line` cuts at commas/full
stops, max 8 words; "Oh, oh, oh" x100 over a held note -> trimmed to three. `HEAR_V` = 2 so songs written down by v74
are redone; the raw Whisper pieces are now saved (`chunks` in the .heard.json).
**Karaoke PC memory, settled Dec 11, 11:03 am: 16 GB, 14.9 GB usable (was 4.9).** Two separate problems: (1) the
BIOS (Del at power-on -> Advanced -> UMA Frame buffer Size) had the graphics holding 3G; now 1G. (2) one of the two
spare Kingston 8 GB DDR4-2666 sticks Andrew fitted is bad: Windows showed "16 GB, 2 of 2" but the BIOS only brought up
8192 MB. Now running the PC's original 8 GB stick + the good Kingston. Windows settings were never the cause
(msconfig/bcdedit clean). PC is on a Windows 11 preview build (26300). "Auto Power On" in the BIOS was Power Off;
Andrew was told to set it to Power On (not confirmed). Voice timing / Whisper now have real headroom.

**11. THE TICKER CAN BE OFF: the karaoke PC stands in (PC version 76, merged Dec 11 ~11:35 am).** Andrew unplugged
the ticker and lost the apps, because both pages are served by the Pi. Now:
- **One address that always works: `http://karaoke.local/` (the app) and `http://karaoke.local/play` (guests)**, or the
  PC's IP (192.168.4.90 at last check). The player (`barkaoke.py`) runs a "front door" on port 80 (`Front`,
  `front_door`; also `/app` and `/play` on :5555). Ticker on -> it sends you to the ticker. Ticker off -> to the PC.
- `standin_loop` checks the ticker's port 80 every 15 s (`ticker_hosts`: 192.168.5.0, ticker.local). 3 misses (~45 s)
  -> starts `ticker.py --standin --port 8080` from `C:\ProgramData\karaoke\standin\` (its own copy of ticker.py,
  the two pages, icons, fonts; log `standin.log`). Ticker answers twice -> stops it. The stand-in also exits by itself
  when the player says the ticker is back, or the player is gone for 3 min.
- `--standin` (ticker.py): no LEDs, no Spotify, karaoke link forced to 127.0.0.1:5555, only `pikaraoke_loop` + the web
  server. Both pages get `<body class="standin">`: the app shows a banner and its Music part only; the guest page
  shows Music only (no trivia / pick'em, the stand-in has no real scores).
- The TV's "scan to pick your song" code now comes from `/api/qr` (pip `segno`) and points at the PC's front door,
  so it works with the ticker on or off; the old built-in code (ticker's address) stays as the fallback.
- Limits: the stand-in has its own empty play counts (Basement Top 10 is empty while the ticker is off; plays during
  that time aren't added to the ticker's counts); jukebox/Spotify control needs the ticker.
- Tested in the cloud workspace end to end (takeover after ~45 s, both pages through the front door in a phone
  browser, the TV code). NOT tested: on Windows (port 80 bind + firewall rules "Karaoke front door" 80 and "Karaoke
  stand-in apps" 8080 added by apply.ps1), karaoke.local from phones, and the hand-back when the ticker returns.
  Check `http://localhost:5555/api/standin` on the PC: ticker_up, running, listening, front, note.

**12. Guest page: one tap, no wait for ready songs, and a Remove button (PC version 77, merged Dec 11 ~12:50 pm).**
Andrew: "there's such a pause after you hit a song", then "does it really need double tap? how about a remove button".
- No more tap-twice anywhere on the guest page: one tap on a list song or a search result puts it in line.
- Songs already on the PC with checked words skip the YouTube search (that was the pause): the player's `/api/ready`
  now returns `[ok, youtube id, title, seconds, channel]` per song and `play.html` `readyHit` builds the pick from it.
  Other songs still need the search (button shows "Finding…", a few seconds).
- Guests see **✕ Remove** on their own songs in "Up next" (`button.unpick` -> POST /api/songs `{action:"unpick"}` ->
  `PIKARAOKE.unpick` / `SPOTIFY.unpick`; refused unless the name matches the song's singer). `guest_line` rows now
  carry the player's `id`. Names are on trust: someone typing another guest's name could remove their song.
- Follow-up the same hour (ticker only, no PC version change): Andrew saw "Finding…" then the button just went back
  to Sing. The song HAD been added (it went straight to playing because the line was empty), but nothing on screen
  said so. Now a green bar at the bottom of the screen (`flash`, `addedMsg`) says "✓ <song> is in / You're number N
  in line / It's starting now!", red when it couldn't be found or was refused, and the button reads "✓ Added" for 6 s.
- Also: the PC's address was seen as 192.168.4.100 (not .90) at 12:35 pm; no router reservation yet.

**13. Songs singers actually pick go first for voice timing (PC version 78, merged Dec 11 ~1:05 pm).** Andrew sang
"Sweet Caroline" (sing-along, `5JfU4PKgmJc`): words two full lines ahead by the end. Its words were still the QUICK
kind from Dec 10 (borrowed from the karaoke version, shifted -20 s, never reviewed, no voice timing): one of the ~170
sing-alongs voice timing hadn't reached. Fixes: (a) asked the PC by hand to voice-time it next (`/voice?file=`);
(b) `want_voice` in the word finder's `watcher`: any sing-along playing or in line that has no voice timing goes to
the front of `VA_FIRST` (done as soon as nothing's playing; keeps its place if a guest interrupts). Also fixed a
busy-loop the worker would have had while `VA_FIRST` waited during a song. Check after: its cache JSON should show
`via: "voice"`; ask Andrew to sing it again.

**14. Top 10 showed "Sweet Caroline" twice (ticker only, merged Dec 11 ~1:15 pm).** One row was Spotify's count
(Neil Diamond), the other the karaoke PC's copy (no artist). `Plays.merged` now adds copies of a song together for the
Top 10 and "most asked for" (`Plays.copies`: same title, and same first artist or one side has no artist); remove
hides every copy. Counts are simply added; if one play was ever recorded under both copies it counts twice.

**15. "Current song is not the real singer" (PC version 79, merged Dec 11 ~1:30 pm).** "I Never Lie" played a The
Voice contestant's performance (`VwAVaiU4Q7k`, channel "The Voice"). Nothing in its title says "cover", the live rule
only scored it low, and once it was on the PC it was listed first like any local copy (flat score 10, and its words
had been "checked"). Fixes in `barkaoke.py`: `SOMEONE_ELSE` / `someone_else()` (talent shows, show channels,
`X sings "Song"`, `"Song" by Artist` uploads; never applied to VEVO / Topic channels) scores 0.5 unless "cover" was
asked for; copies on the PC are no longer first just for being there (other-singer / cover / never copies go to the
bottom with `other: true`; words-checked copies go before unchecked ones); `/api/ready` leaves out anything that
isn't the record itself, so the one-tap pick can't choose it; `purge_junk` retires talent-show copies even when a
guest's tap fetched them (this one goes to `retired` at the next player start). `play.html` list taps skip
`other` results. Known leftover: a lyrics channel whose name is in its own title ("... | BUGG Lyrics") still counts
as "trusted" (5.0); the Garth Brooks "Friends in Low Places" sing-along on the PC is one of those.

**16. Guest page said "Couldn't find" for songs that are on the PC (ticker only, merged Dec 11 ~1:40 pm).** The
list-tap check compared the song name against each result with `norm()`, which cuts everything after " - ". Every
result titled "Artist - Song" became just the artist and was thrown out ("Zach Bryan - Something In The Orange" ->
"zachbryan"). Andrew hit it on 3 of the Top 10. It is also how the Voice contestant got picked for "I Never Lie": it
was the only result without " - " in its title. Now the check uses the whole title (`flat` / `whole` in the
`#sgIdeas` handler). Same push: Top 10 also merges a PC copy whose name is the wrong way round ("Morgan Wallen &
Jelly Roll" by "Been By Now"; `Plays.copies` swapped rule).

**17. Word finder's scorecard was crashing (PC version 80, merged Dec 11 ~1:55 pm). MY BUG from v72.** Songs whose
words were written down (Whisper) saved their voice record without "took"; `voice_summary` did `va["took"]` ->
`KeyError`, so every `/status?grades=1` / `?voice=1` request failed (60 times in the log by 1:16 pm): the app's
Karaoke report cards and Voice timing box couldn't load. The worker itself was never affected. Fixed (`.get`), the
written-down count now comes from the saved files (`wrote`, `wrote_failed`; the old `heard` key clashed with the
median-heard number), and new written-down songs save `took`.
"Something in the Orange" (`lA8F9sIhGdg`), Andrew 1:19 pm: "wrong after half way". The PC already knew: three
methods overnight all judged "off" by the singing check, two lines share one time (130.7 s), and the guest page said
"words still being checked". Queued for voice timing at 1:16 pm by the picked-songs-first rule. Check its result.

**18. Voice timing can now run WHILE songs are playing, for picked songs (PC version 81, merged Dec 11 ~2:10 pm).**
Andrew: "why didn't it try to do it on the fly rather than use the bad version?" Until now voice timing only ran with
nothing playing. Now (`voice_one` busy mode, `queued_now`, worker's `busy_try`): a sing-along that a singer picked
(playing or in line, in `VA_FIRST`) is voice-timed during other songs, on 2 threads (`voicealign.py --threads=2`,
`voice_busy_threads`) at low priority; songs waiting in line go before the one already on; it stops at once if a new
song needs its first words, and keeps its place. A job started at full speed while idle is still stopped when a song
starts, then restarts gently. Off switch: `"voice_while_playing": false` in wordfinder.json. The guest page warns when
a picked song's words aren't checked. Tested with a stand-in for the heavy tool (runs during a song, gets --threads=2,
result put to use, gives way to a new song). NOT measured on the PC: how long it takes on 2 threads, and whether the
TV's video stays smooth while it runs. Watch the first party night; the log says "voice timing started while a song
is playing".
A song that starts straight away (empty line) still plays its first time on whatever words it has: 5 minutes of
work can't be done in zero seconds.

**19. A picked song with FAILING words is fixed before it plays, like a brand-new song (PC version 82, merged Dec 11
~2:40 pm).** Andrew: "not really on the fly, but process it like it was the first time if it gets failing grades."
- Word finder: `fixable()` = sing-alongs whose grade fails and that haven't had voice timing; in `/status` as
  `fixable` (+ `voice_secs`, `voice_running`). The player's `/now_playing` gives `holding_file` while it holds a song;
  the watcher puts that song first for voice timing. Voice timing now treats "a song is on the TV" as the busy case
  (held song = nothing on, so it runs at full speed); a picked song's job is no longer killed when another song starts.
- Player (`barkaoke.py`): `needs_fix(e)`; the "up next" card holds such a song with a countdown ("Getting the words
  right…") until the word finder says it's fixed, at most `fix_wait` (420 s), then it plays as it is and isn't held
  again. `advance()` lets ready songs go ahead of ones being fixed; a held song steps aside after 8 s when another
  singer's ready song is waiting, and keeps being fixed during that song. Off switch: `"fix_first": false` in
  barkaoke.json.
- Guest page: picking an unchecked song says it may take up to about 5 minutes and that Ready now songs go first.
- LIVE-TESTED in the cloud workspace with the real player and word finder and a 14 s stand-in for the heavy tool:
  (1) failing song alone: held, fixed, released, plays; (2) failing song then a ready one: ready one plays first, the
  failing one is fixed meanwhile and plays next with the new words. NOT tested on the PC with the real 5-minute job:
  watch the first real hold (TV shows the countdown; log: "picked by a singer…", "voice timing put to use").
- Only FAILING songs are held. A song that passes its grade but isn't voice-timed yet plays at once and is
  voice-timed in the background (item 18).
Note for Andrew's "Nine Ball was fast": it had no wait because its 5 minutes were done at 7:45 am, in the background.

**20. PLAN: move the heavy word work to a rented graphics card (RunPod). Decided Dec 11 ~1:50 pm, NOT built.**
Why: voice timing takes ~5 min a song on the karaoke PC's processor; Andrew is fine with up to ~$20/month.
- Agreed shape: the box at the TV (PC now, maybe a Pi 5 for a second unit later) downloads the video and plays it;
  it sends only the song's SOUND to RunPod; RunPod does all the words work (isolate the voice, time every word,
  write words down when there are no lyrics, grade) and returns one words file. Downloads stay at home because
  YouTube tends to refuse data-center machines. Today's quick method stays on the PC as the fallback.
- Order: voice timing first (proves the hand-off), then the rest of the words work.
- RunPod account: exists, connected to Claude as a custom connector (`https://mcp.runpod.io/`, tools
  `mcp__Runpod__*`; Andrew signed in himself). At 1:55 pm: balance $0.00 (prepaid), no endpoints, nothing created.
  Andrew must add credit himself. RunPod's rules for these tools: every billable create needs the plan + hourly price
  shown to Andrew and his "go" first; list what was created afterwards.
- Not decided/unknown: how the worker image gets built (RunPod can build from a GitHub repo; the MCP tools can't
  build images), exact price per song, cold-start time. Listed price seen Dec 11: RTX 3090 $0.50/h, RTX 4090 $0.89/h.
  RunPod's own guides are readable through `mcp__Runpod__list-guides` / `read-guide` (golden paths 03, 05, 09, 23, 26).
- The gaming PC with an NVIDIA card was the free alternative; Andrew leaned to RunPod.
- **Status 2:05 pm: $50 credit added. Plan + price shown to Andrew (one serverless endpoint `karaoke-words`, pools
  AMPERE_24 at $0.75/h serverless, fallback AMPERE_16 at $0.58/h, min 0 / max 1 worker, 60 s idle, no volume; a public
  PyTorch image that fetches the handler from this repo at start, because `create-endpoint` needs an image and the MCP
  tools can't build one). He has NOT said go. Nothing created, nothing spent.**
- **Status 2:20 pm: RunPod speed test attempted, did NOT run; RunPod now PAUSED.** Andrew said go for the speed test.
  Created serverless endpoint `karaoke-words`, id `29iyc5gtdj9abh` (image `runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404`,
  pools AMPERE_24 + AMPERE_16 excluding L4, start command installs demucs/transformers/runpod and fetches
  `runpod/handler.py` from this repo). Every worker's container exited ~40-80 s after starting, before taking a job;
  the tools returned no container output, so the cause isn't known (best guess: pip on the Ubuntu 24.04 image; a
  venv version of the command was set but not seen running). Both test jobs were cancelled. The endpoint is left in
  place with workers max 0 so it cannot run or bill. Nothing else was created. `runpod/handler.py` itself starts fine
  (tested locally with the RunPod SDK's test mode).
- **Then the other chat reported a much faster method (Andrew, 2:13 pm): ~10 s a song on a 2-core cloud machine
  vs ~320 s today, 95% of lines within 0.4 s of hand-made timing, 97% within 1 s; a lighter tool removes the music
  and a small model built for sung lyrics does the listening; both MIT-licensed from GitHub.** If that holds on the
  karaoke PC, a rented graphics card isn't needed for timing at all. RunPod stays parked until that's settled.
- **The second chat reported (2:50 pm by Andrew's clock): fast voice timing is built and merged as PC version 83, see item 21. It
  did not need a graphics card. The voice parts of `wordfinder.py` are free for either chat again; `git pull` first.**
- **TWO CHATS ARE NOW WORKING ON VOICE TIMING.** Andrew started a second chat at extra effort on the "5 minutes a
  song" problem (`TASK-voice-timing.md`). To avoid stepping on each other: that chat owns `karaoke-pc/voicealign.py`
  and the voice parts of `karaoke-pc/wordfinder.py` until it reports; this chat holds off on those files. Whoever
  works next: `git pull` first, read items 10-20, and bump `pc-version.txt` from whatever main says (82 at 2:05 pm).
  The extra-effort design may assume a rented graphics card is available (this item).

**21. FAST VOICE TIMING: the same job in seconds (PC version 83, merged Dec 11 ~2:50 pm by Andrew's clock). Built in the second chat
(the extra-effort one). NOT yet seen running on the PC.**
Andrew's ask: make voice timing much faster than 5 minutes a song (`TASK-voice-timing.md`).

*What it is* (`karaoke-pc/fastvoice.py`, new; same command line and result file as `voicealign.py`, which is untouched):
1. Music taken away by Spleeter's 2-stem U-Net: Deezer's published weights (`2stems.tar.gz` from their GitHub release,
   MIT) run in PyTorch. `read_checkpoint()` reads the TensorFlow checkpoint with plain Python; TensorFlow isn't needed.
2. Listening by a small model made for SUNG lyrics: Huang, Benetos & Ewert, "Improving Lyrics Alignment through Joint
   Pitch Detection" (ICASSP 2022), `github.com/jhuang448/LyricsAlignment-MTL` (MIT; three checkpoints, pinned to commit
   `dde5139` and checked by size and SHA-256 on arrival). Their "Baseline" model sets the timing, their "BDR" helper
   says where lines start, their "MTL" model lines the song up a second time by itself.
3. The lyrics as sounds (CMU dictionary via `pip cmudict`; unknown words sounded out with the weights inside
   `g2p_en`, installed `--no-deps` because its own code needs nltk downloads) laid over that with the same forced
   alignment as `voicealign.py`.
4. **`sure`**: a line both models put within 0.3 s of each other. Per song, `sure` = the share of such lines.
Models: about 200 MB, fetched once into `C:\ProgramData\karaoke\models\fast` (by `apply.ps1`, or on first use).

*Measured in the cloud workspace (2 cores, no graphics card) on JamendoLyrics, English: 20 real songs (pop, rock,
hip-hop, reggae, metal, R&B), 868 lines, word times made by hand.* Run through the real program, one song at a time:

| | Lines within 0.4 s | Within 1 s | Typical miss | More than 5 s out | Seconds a song |
|---|---|---|---|---|---|
| **Fast voice timing (as shipped)** | **94.7%** | **97.1%** | 0.04 s | 1.2% | **17** (2 threads, whole program) |
| Slow voice timing on the PC (10 country songs, vs label captions; different songs and yardstick) | 74% | 87% | 0.13-0.32 s | clumps of 15-35 s | 320 |

- Where the 17 s go: start-up and loading 3-4, decoding 0.9, taking the music away 6.5, listening (three models) 5.5,
  fitting 0.7. One listening model and no second opinion: about 10 s.
- **`sure` works as a warning, which `conf` never did for the slow way:** sure lines (90% of all) are within 0.4 s
  98.0% of the time; unsure lines 64.7%. Songs with `sure` >= 0.85: 17 of 20, every one of them 90%+ on time. The three
  below 0.85 scored 77%, 79%, 80%.
- Why these parts (all on the same 20 songs): MTL model alone 89.5% / 92.2% (5% of lines more than 5 s out); Baseline
  alone 92.7% / 96.0%; Baseline + line starts 94.7% / 97.1%; averaging the two models + line starts 94.9% / 96.8% (no
  better, so the second model is only the second opinion); vocals net alone instead of both Spleeter nets: 1 point worse.
- Same failure kinds as the slow way, just rarer: a line after a long instrumental break put at the start of the break
  (40 s out), sung "ah / whoa" lines, a repeated chorus slid by one repeat, one R&B song it hears poorly (`sure` 0.38).
- What plays after the word finder's own rules (`fast_apply` = `voice_merge` + the gates), starting from rough timings
  like the quick method's: 19 of 20 songs used; on those about 98% of lines within 0.4 s and none more than 5 s out
  when the rough timing's spacing is right (86-93% over all 20 songs depending on how bad the rough timing was; the
  20th song is left as it was).
- The "near" try (lines held within 20 s of the rough timing) never won on these songs, with good or bad rough
  timing. It costs half a second, so it's still there.

*In the word finder* (`wordfinder.py`, section 3h: `fast_one`, `fast_apply`, `fast_summary`, `fast_verdict`,
`fast_on`, `fix_secs`; the slow way's code is unchanged except one line in `voice_apply` and one in `want_voice`):
- `fast_one()` runs first in the worker's loop. Nobody singing: every sing-along that hasn't had it, the
  label-captioned ones first. Result in `words-cache/voice/<song>.fast.json`, notes in the song's cache under `fa`
  (`sure`, `took`, `vs_caps`, `vs_voice` = against the slow way's result, `vs_now`, `use`).
- **The test (`fast_verdict`): it changes nothing that plays until, on THIS PC, it has been scored against the label's
  captions on at least 5 songs / 150 lines that the slow way was also scored on, and is no more than 5 points behind
  the slow way (and at least 60%).** The evidence is kept in `words-cache/voice/fast_test.json` and only grows.
  `"fast_use": true / false` in wordfinder.json overrides the test; `"fast": false` stops it running at all;
  `"fast_test": {"songs": .., "lines": .., "behind": .., "least": ..}` changes the bar.
- Once it passes: used on sing-alongs the slow way hasn't done (`va` missing). Same rules as the slow way: lines that
  break from their neighbors are put back, label captions keep their line times and get the word-by-word fill. Needs
  `sure` >= 0.6 and 70% of lines kept. Grade A when both are 0.85+, else B (`vcheck.how` = "fast"). Old lines stay in
  `lines_before_voice`. **The slow way still does every such song later, when nobody's singing, and its result then
  replaces the fast one** (that order can be flipped once the PC's numbers are in).
- While people are singing (and only once it's in use): only the songs they picked, on 2 threads. A picked or HELD
  song (item 19) gets the fast pass first, so the hold should last seconds; if the fast result isn't good enough the
  slow job takes over exactly as before. `/status` `voice_secs` says ~25 s for a held song the fast way hasn't tried.
- It gives way to a new song's first words, and background work gives way when somebody gets in line.
- Safety: 4 failures in a row switch it off (`voice.fast.off` says why); a failed model download is retried after 15
  minutes; a song whose words are redone is scored again by itself.
- `/fast?file=<video file name>`: do this song next (by hand). `/status?voice=1` -> `voice.fast`. Phone app: Karaoke ->
  report cards -> "Fast voice timing" box (done / to go, seconds a song, fast vs slow on the same songs, in use or not).

*Tested:* the alignment numbers above (real songs, real program). Live in the cloud workspace with the real word
finder, the real `fastvoice.py`, a stand-in player and 13 of the test songs set up as sing-alongs whose words were 3-8 s
off: it downloaded its models, passed its test on 5 label-captioned songs, then fixed the 8 failing songs (319 lines:
0% within 0.4 s before, 95.6% after, 98.7% within 1 s, worst line 3.2 s), a picked song during another song (2
threads, 17 s), a held song, and gave way to a new song. Also run under torch 2.5.1 (the PC's version).
*NOT tested:* Windows and the karaoke PC itself (speed, the installs in `apply.ps1`, written without PowerShell here);
country songs; videos with a talking intro; the slow way on the same test songs (its models can't be downloaded in
the cloud workspace, so the head-to-head happens on the PC, against the label's captions).

*Check on the PC first:* update.log shows "fast voice timing: models ready"; `status?voice=1` -> `voice.fast.off`
empty, `done` climbing, `secs_a_song`; after a few idle minutes `same_songs` (fast vs slow) and `trusted` / `why`;
wordfinder.log lines "fast voice timing worked out in N s" and "fast voice timing put to use". Then Andrew's ear.

*RunPod (item 20):* if the PC's numbers hold, a rented graphics card isn't needed for timing. Leave it parked.

*Next, once the PC has numbers:* (a) if fast is as good as slow, make it the main method and run the slow way only on
songs where `sure` is low; (b) hold a NEW sing-along the ~20 s until its fast timing is in, so first plays are
voice-timed from the first line (add "no fast timing yet" to `fixable()`); (c) keep `fastvoice.py` loaded between
songs to save the 3-4 s start-up; (d) numbers in lyrics ("24", "1999") are skipped, spell them out.

**22. WHY FAST VOICE TIMING TOOK A MINUTE ON THE PC, first move (PC version 85, Dec 11 ~3:30 pm by Andrew's clock;
second chat). Step 1 of the plan in the line at the top. NOT yet seen on the PC.**
The 17 s was measured on a 2-core cloud machine at normal priority. On the PC the job ran with three brakes on, all of
them there to protect the TV's video and none of them needed when nothing is on the TV:
- `LOW` = Windows' idle priority class (set twice: by the word finder and inside `fastvoice.py`);
- the word finder is a Scheduled Task registered without `-Priority`, so it runs at task priority 7, and Windows
  hands that down to everything it starts: below-normal CPU, LOW disk priority, LOW memory priority
  (Microsoft's table: learn.microsoft.com/windows/win32/taskschd/taskschedulerschema-priority-settingstype-element);
- 7 threads on a 4-core chip (`cpu_count() - 1`), which stalls whenever anything else needs a core.
Which of these matters, and how much, is NOT known yet: nobody has looked at the per-step times on the PC.

*Changed in 85:*
- `fastvoice.py --priority=below` + `unthrottle()`: below-normal priority instead of idle, memory priority and disk
  priority back to normal, Windows 11's power throttling for background work switched off for this one program. Each
  result's `mode.set` says which of those Windows accepted (`cpu`, `mem`, `qos`, `io`). Written without a Windows
  machine: the calls are standard (SetPriorityClass, SetProcessInformation, NtSetInformationProcess) but UNTESTED;
  if one fails the job still runs and `mode.set` shows it.
- `wordfinder.py` `fast_one`: nothing on the TV -> `--priority=below`, threads = half the logical cores (4 on this
  PC; `"fast_threads"` in wordfinder.json to change). A song on the TV -> exactly as before (idle priority, 2
  threads). `"fast_gentle": true` = always the old way.
- The scorecard now says where the seconds go: `status?voice=1` -> `voice.fast.steps` = `{"gentle": {...}, "quick":
  {...}}`, each `{n, total, start, sep, listen}` (typical song; start = program start + PyTorch + loading models,
  sep = reading the sound + taking the music away, listen = listening + fitting). "gentle" covers every job run
  before 85 (their step times were already saved in each song's `fa.secs`), "quick" the new way. The phone app's
  Fast voice timing box shows both lines. `secs_a_song` follows the quick way once 3 songs have been through it.
- Results are identical to 83's and 84's (same timings line for line on the test song); only how the program is run changed.

*Read it like this:*
- quick is clearly faster than gentle -> the brakes were the problem; see how far it got.
- "getting started" is a big share (say 10 s or more) -> keep `fastvoice.py` loaded between songs (one long-lived
  helper that takes songs one after another): that removes it almost entirely. Not built.
- "taking the music away" + "listening" still dominate at 30 s or more -> that's this chip's real speed, and step 2
  (the gaming PC with the NVIDIA card as a helper on the home network, karaoke PC as the fallback) is worth
  building: expect roughly 5-10 s a song there. Needs the card's model and memory. Not built.
- Not touched: the Scheduled Task's own priority (`New-ScheduledTaskSettingsSet -Priority 4` in apply.ps1 would lift
  the word finder and everything it starts to normal disk and memory priority). Worth trying if `mode.set.io` comes
  back false or "getting started" stays slow.

**23. A HELPER ON THE HOME NETWORK does the fast voice timing (PC version 87, Dec 11 ~4:25 pm by Andrew's clock; second
chat). Built and tested with a stand-in helper; the graphics-card path has NEVER RUN. Andrew said yes to building it.**
Why: item 22's brakes were not the problem. Three readings on the PC (3:54, 4:05, 4:12 pm) settled at about 54 s a
song with every Windows setting accepted; 46 of those seconds are taking the music away (26) and listening (20). That
is this chip's real speed, about four times slower than the cloud machine the 17 s came from. Andrew has a gaming PC
with an NVIDIA card on the same network.

*How it works:*
- `fastvoice.py --serve <models> --port=5560` on the faster computer: keeps the five models loaded (on the card when
  PyTorch can really use it, `pick_device()`; otherwise that computer's processor), one song at a time, lets the
  models go after 15 idle minutes. `GET /ping`, `POST /align` (first line = JSON with the lyrics, then the song's
  sound as plain 16-bit samples). Answers the home network only.
- Every 30 s it tells the karaoke PC "I'm here": `GET http://karaoke:5556/helper?port=5560&name=..&device=..`
  (tries `karaoke`, then `karaoke.local`). The word finder remembers the caller's address (`HELPER`, good for 120 s).
  No address has to be typed anywhere. `"fast_helper": "http://x.x.x.x:5560"` in wordfinder.json pins one;
  `"fast_helper": false` = never use one.
- Word finder `fast_one`: helper there -> `fast_remote()`: unpack the video's sound here with ffmpeg (about a second),
  send it with the lyrics, get back the same result `fastvoice.py` would have written (`mode.pri` = "helper",
  `mode.device` = "cuda" or "cpu"). Helper missing, busy-failing or erroring -> `fast_local()` (the old way) for that
  song, and the helper is left alone for a minute. Same test, same gates, same `fast_apply` either way.
- The sound goes as plain samples (about 40 MB a song) so the result is the same, line for line, as the local way
  (checked). Sending the packed sound track (4 MB) also works (`fmt: "file"`) but shifted a tenth of the lines on the
  test song, so it is not used. On Wi-Fi the 40 MB may cost a few seconds; that shows up as "unpacking and sending".
- The helper restarts itself when `pc-version.txt` on main changes, fetching the new `fastvoice.py` first.
- Scorecard: `voice.fast.helper` = `{on, name, device, jobs, fails, error, seen_ago}`; `voice.fast.steps.helper` =
  `{n, total, start, sep, listen, device}` (start = unpacking + sending). The app's Fast voice timing box shows
  "Helper on: NAME (its graphics card does the work)" and the helper's own time line.

*Setting it up (Andrew, once, on the gaming PC, PowerShell as administrator):*
`Set-ExecutionPolicy -Scope Process Bypass -Force; irm https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc/setup-helper.ps1 | iex`
It finds the card (nvidia-smi), installs Python 3.12 if missing, a private venv in `C:\ProgramData\karaoke-helper` with
`torch==2.7.1` from PyTorch's `cu126` index (`cu128` for an RTX 50-series card, `cpu` with no NVIDIA card), the timing
program and models, a firewall rule (port 5560, local subnet only) and a start-up task "Karaoke helper" (SYSTEM).
It ends with a test run and says whether the card was used and whether the karaoke PC answered. Remove with
`$env:KARAOKE_HELPER = "remove";` in front of the same line. Log: `C:\ProgramData\karaoke-helper\helper.log`.
WRITTEN WITHOUT POWERSHELL OR WINDOWS TO TEST ON. If a step fails, the window says which.

*Also in 87, Andrew's ask from 3:35 pm (a long line and the mini PC):* while people are singing, only songs among the
next 3 in line (`"voice_window"` in wordfinder.json; the held song counts first) get voice-timed on this PC, in play
order with failing ones first, for both the fast way (`fast_one`) and the slow way (`voice_one`). As songs finish and
the line moves up, the next ones come into view. With a helper on, every picked song is done (it costs this PC a
second each). The watcher keeps the line's order in `STATE["line_order"]`. This also fixes the first chat's note from
3:25 pm (Zombie done ahead of Dreams).

*Tested in the cloud workspace (real word finder, real `fastvoice.py`, a stand-in player, the helper running on the
same machine's processor):* results through the helper identical to the local way; six songs in line with one
playing and no helper -> only the next three done, in order; line moves up -> the next ones done; helper comes on ->
the rest done at once through it; idle library pass through the helper; helper killed mid-song -> that song done
locally, helper left alone, retried later. Also run under torch 2.5.1.
*NOT tested:* a graphics card (none here: `.to("cuda")` paths are written carefully but unrun), torch 2.7.1 on
Windows, the setup script, name lookup of `karaoke` from the gaming PC, Windows firewall both ways.

*First things to check after Andrew runs the setup:* the setup window's last lines (card used? karaoke PC answered?);
`status?voice=1` -> `voice.fast.helper.on` true and `device` "cuda"; `voice.fast.steps.helper.total` (hoping for
under 10 s); wordfinder.log "a helper is here: NAME at http://..."; if the karaoke PC didn't answer by name, rerun the
setup with `$env:KARAOKE_PC = "<its address>";` in front, and give the PC a router reservation.

*Not done:* the slow way (Demucs) and writing words down (Whisper) still run on the karaoke PC; the helper could take
those too. Keeping `fastvoice.py` loaded on the karaoke PC (saves 7 s when there's no helper).

**First check by ear (Dec 11, 12:47 pm):** Andrew sang Zach Bryan "Nine Ball" (voice-timed 7:45 am, every line
kept): "almost perfect". Same hour, "Sweet Caroline" (still quick timing, not voice-timed) was two lines ahead at the
end. So far the ear agrees with the numbers: voice-timed = good, not yet voice-timed = can drift.

Spotify is now installed and signed in on the karaoke PC (Andrew, Dec 11 7:30 am) -- "Jukebox on the PC" untested.

Still open: ~~Spotify on the karaoke PC~~ for "Jukebox on the PC" (Andrew has to install and sign in); confirm by ear;
~5.5 min a song means the ~180 sing-alongs take about two quiet nights.

**24. THE FAST WAY IS THE VOICE TIMING; the slow way is a backup (PC version 89, Dec 11 ~5:25 pm by Andrew's clock; second
chat). Also: report cards through the ticker.**
Andrew at 4:51 pm: "At this point we are only doing the fast way. I think testing is over", then "Or is there value"
(in keeping the slow way). Answer given, from the PC's own 4:39 pm numbers: as the main method, none (same 11 songs:
fast 67% of lines within 0.4 s of the label's captions, slow 61%; about 54 s a song against 5+ minutes). The one job
worth keeping: a second try at songs the fast way can't fix (17 of its first 64 results were not sure enough to use).
- `slow_mode()` in wordfinder.py, wordfinder.json `"voice_slow"`: **"backup" (default)** / `true` = every song, as
  before 89 / `false` = never.
- Backup = `voice_one()` only takes a sing-along whose words FAIL their grade and that the fast way has had its go at
  without using its result (`slow_backup`), only while `idle()` (nothing playing, nobody in line); it stops within
  seconds when someone gets in line and comes back later. One try a song (`VA_SEEN`, keyed to the saved words' time
  stamp, like `FA_SKIP`). `/voice?file=` by hand still runs the slow way on any song (`VA_HAND`).
- `fast_verdict`: no test when the mode isn't "all" (`trusted` true at once; the old fast-vs-slow numbers are still
  shown as "the test it passed"). `fast_use: false` still switches it off by hand.
- `fixable()` (what the player holds): a failing sing-along is held only until the FAST way has had its go (seconds).
  One the fast way couldn't fix plays as it is. `voice_secs` is the fast way's seconds now. Before 89 such a song was
  held for the slow way's five minutes.
- `want_voice`: a picked song goes on the list only if the fast way hasn't had its go; `fast_one` takes it off again.
- `voice_due(c)`: the overnight review now waits for the FAST go (it used to wait for the slow one, which would never
  come). Seen on the pretend PC: when the review redoes a label-captioned song it drops `va`/`fa` (it always did);
  the fast way then times it again in seconds and puts its fill to use. So the slow way's old results stay in use
  until the review redoes that song, then the fast way's take over. Nothing is deleted.
- `voice` in `/status?grades=1` has `slow` (the mode) and `backup_left`. The app shows "⚡ Voice timing" (the fast way)
  first and "🎙️ Slow voice timing (backup only)" under it; an older word finder still gets the old two boxes.
- `hear_one` (words written down from the singing, Whisper via voicealign.py --hear) is untouched.
- NOT changed, on purpose: songs the slow way did but whose result wasn't used (`va.use` "") stay as they are; the
  fast way doesn't take those over. Worth a look later.

REPORT CARDS THROUGH THE TICKER. Andrew's phone showed "📊 Song report cards" stuck on "Loading…" twice (the app
asked the PC's port 5556 straight from the phone and that request never finished; the PC itself answered fine at
4:39 pm, so it's the phone-to-PC hop; exact cause not found).
- ticker.py: `GET /api/wf?grades=1` and `/api/wf?redo=<file>` (`PiKaraoke.wf`) ask the word finder from the ticker
  (20 s limit) and hand the answer back; 502 with the reason when the PC doesn't answer. Works in stand-in mode too.
- index.html: `wfGet` asks the ticker first (25 s), then straight from the phone as before (12 s), and then says so,
  with both reasons in small print, instead of "Loading…" for ever. If Andrew sends a screenshot of that small print
  it says which hop failed ("no answer in 25 s" = the PC's word finder is slow or down).

Tested here (pretend PC: 12 real songs, the real wordfinder.py and fastvoice.py, a stand-in player, and a STAND-IN for
voicealign.py because its models can't be fetched in the sandbox): fast trusted at once; a held failing song done
first (21 s) and let go; 8 failing songs fixed; 2 songs given another song's words stayed "not sure" (0 and 0.28),
were not held, and got one slow try each once the room was quiet; the slow job stopped within 14 s of a singer
getting in line and started again after; a broken slow result is not retried; `/voice` by hand works;
`voice_slow: false` never starts it; `voice_slow: true` behaves as 87 did (still testing, `voice_secs` 300).
App: four cases in real Chrome (new ticker / old ticker / PC not answering / both hanging -> message after 37 s), the
Redo button through the ticker with awkward file names, and the two boxes for each mode. No tracebacks.
NOT tested: on Windows or the real PC; the real voicealign.py in backup mode.

**25. Fill in misheard words from the lyrics site's PLAIN lyrics (Andrew's idea, Dec 11 5:07 pm). STEP 1 BUILT (PC
version 90, look only); the fill itself is NOT built.**
STEP 1, version 90 (section 3i in wordfinder.py):
- `plain_one()` runs first in the worker loop, only while `idle()`: one sing-along with `words_from: "heard"` (6+ lines)
  is looked up (`plain_records`: the same three searches as `candidates`, keeping every record that has
  `plainLyrics`), its lines (`site_lines`, [tags] dropped) matched word for word against the heard words
  (`word_match` / `same_words`: a true longest-common-run, because Python's difflib jumps between repeated choruses
  and scored one song 0.28 that is really 1.00). Result in the song's saved words as `pl` = {v, at, records, match,
  heard, site, missing, site_lines, lines_missing, id, name, timed, good}. One look a song (`PL_SEEN` by time stamp;
  the overnight review drops `pl` with the rest, then it's looked up again). Site not answering: nothing is marked,
  it tries again in 15 minutes (`PL["wait"]`).
- `good` = match >= 0.5 of the heard words, 25+ heard words. Measured on the 20 test songs: the same song with 1 word
  in 3 missing AND 1 in 3 wrong still matches 0.62+; a different song's words never matched above 0.27 (380 pairs).
- `timed: true` on a record means the site has TIMED lyrics for a song the PC treated as having none (the site was
  probably unreachable when the song was first done): that song should simply be redone.
- `/status?grades=1` -> `voice.plain` {on, heard, left, looked, found, good, timed, missing (typical share of the
  site's words nobody heard), songs [...up to 60, by name], waiting}. App: "📖 Words a computer heard" under the voice
  boxes, with the songs listed. If it says "None", Andrew's couple of songs have a different problem (timing on
  hard passages, not missing words): ask him which songs.
- `"plain": false` in wordfinder.json switches the look off. `"lyrics_site"` overrides the site's address (tests).
- Tested on the pretend PC with a stand-in lyrics site and five songs given damaged "heard" words: right record
  88-92% (picked over a wrong record offered first), a wrong song's words 12% (left alone), nothing on the site,
  a record with timed words flagged, the site down (waits 15 min; the fast way carries on). App box rendered in
  Chrome for each case. NOT tested: against the real lrclib.net (blocked in the sandbox), on the real PC.
WHAT ANDREW ASKED, and the plan for step 2:
Andrew: "on a couple songs when words get a little difficult to understand it misses it... that site we used at first
to match with Spotify to get lyrics... It would run alongside and match word for word what it's picking up and then
where there is a gap it would fill it in."
- Where words are HEARD today (so hard words get missed): a sing-along with no timed lyrics on LRCLIB and no label
  captions uses YouTube's automatic captions as the words (`from_captions`: "what YouTube heard IS the words",
  `words_from: "heard"`), or Whisper overnight (`hear_one`).
- The gap: `candidates()` only keeps LRCLIB records that have `syncedLyrics`. Records with only `plainLyrics` (the
  words, no times) are thrown away. Plain words were useless without times; the fast voice timing can now time them.
- Plan: for every sing-along with `words_from: "heard"`, look up plain lyrics (same search, keep `plainLyrics`),
  match them word for word against the heard words (same song and version if most heard words turn up in order),
  build the lines from the site's text (a rough time for each from the heard words it matched; lines nobody heard
  go between their neighbors), then let the fast way time them from the singer's voice. Keep what was heard when
  the match is poor (live version, different words). Keep the heard version beside it (nothing deleted).
- Can be built and tested here without lrclib.net (blocked in the sandbox): the Jamendo test songs' words stand in
  for the site, with words knocked out of them as the "heard" version. The live lookup gets proven on the PC.
- First number to get from the PC: how many sing-alongs have `words_from: "heard"`.
- Andrew at 5:18 pm: would it help the timing too ("if a word is missing you go from one word to the next and now
  you're probably off"), or just add time? MEASURED here at 5:25 pm, 20 hand-timed songs, production settings, the
  words damaged on purpose and what's left timed and scored (scratch script `gaps.py`, 3 random draws each):
  all the words 94.7% of lines within 0.4 s (1.2% more than 5 s out) · 1 word in 10 missing 90.4% · 1 in 5 missing
  84.9% · 1 in 5 missing and 1 line in 10 missing 79.8% (5.7% more than 5 s out) · 1 in 5 heard wrong 88.2% · 1 in 5
  missing + 1 in 5 wrong + 1 line in 10 missing 67.3% (10.4% more than 5 s out) · one stretch of 4 lines not made
  out, the rest complete 87.4% (7.1% more than 5 s out). So he's right: missing words cost timing, and complete
  words give it back. It will NOT move the PC's "67% vs label captions": that is measured on songs whose words a
  person typed (nothing missing there). Cost: one lookup and one more fast pass per heard song, once.

**26. BORROWED WORDS: a sing-along that fails gets another version's words, placed by its own singing (PC version 96,
Dec 12 ~3:15 am, extra-effort chat). Brief: `TASK-borrow-words.md`.**
What runs (wordfinder.py section 3j, `borrow_one()`, straight after `fast_one()` in the worker loop, idle only, gives
way to a guest's pick, one song at a time):
- WHICH SONGS: sing-alongs with no words, or whose report card fails `acceptable(g, True)`, once the usual fast voice
  timing has had its go (`fa.v`). A passing song is never read past its grade.
- WHERE THE TEXT COMES FROM, in this order, no two the same text (`borrow_texts`, `caption_texts`):
  "own" its own words when the words grade A/B (right words that won't line up: the (c) and (d) songs);
  "copy" another copy on the PC, either kind, words A/B and not "heard", found by `borrow_twins` (same_song, or every
  word of the shorter title in the longer: 'Zach Bryan - Nine Ball' / '... Nine Ball (Official Audio) Country Music');
  "lyrics site" asked more loosely (`site_texts`: cleaned names, every bracket dropped, then up to three trailing
  words dropped; records kept only if their name's words are all in our title and the artist matches; the record as
  long as the video first); and only if none of those passed, "captions": a person's captions on this video or on
  up to 3 other uploads from the player's `/api/search` (subtitles only, via the existing `captions()`; nothing is
  added to the library). At most 4 texts tried (+2 captions).
- HOW IT'S PLACED: `fastvoice.py --loose` (`viterbi_loose`, `LOOSE` = leave 6.0 a sound, other singing 0.3 a frame):
  a whole line may be left out (it comes back `t` None, `"out": true`), and between lines the path may sit on singing
  it has no words for. No rough timing is used at all. Through the helper when it has the new tool (`"loose"` in the
  request; an older helper answers the plain way, which is noticed and the PC then does it itself for an hour).
- WHAT COUNTS (`BORROW_OK`): "sure" = share of the placed lines both models put within 0.3 s. >= 0.85 and
  `acceptable()` -> the song passes (on time B; A from 0.90). 0.65-0.85 -> used ONLY on a song with no words or with
  on time D, graded C, still failing ("has words now, not proven"). Under 0.65 -> not used. At least 8 lines placed
  and half of the text sung here. Best of the texts = most sure lines.
- KEPT / MARKED: the replaced words go to `words-cache\before-borrow\<song>.json`; `/borrow?file=<file>&undo=1` puts
  them back, `/borrow?file=<file>` tries again. Every song tried gets `bw` {v, at, did, what, tried[...], why, part,
  site} so it isn't tried every night (`BW_V` bump = everything again; a song tried while the lyrics site was down
  gets one more look after 6 hours). The new words carry `words_from` ("copy" / "lyrics site" / "captions"; own words
  keep theirs), `borrowed` {from, what, lines, left_out}, `vcheck` {by "voice timing", how "loose", kept = sure}.
- `hear_one` (writing words down by listening) now waits until borrowing has had its go at a no-words song.
- REPORT: `/status?grades=1` -> `voice.borrow` {on, fixed, from, songs, couldnt[{title, file, yt, why, words}],
  improved, left, bar, running}; the report card rows carry `from` / `placed`. App: "🧩 Words borrowed from another
  version" box with the fixed songs and the "Couldn't fix" list (🟡 has words now, 🔴 nothing) pointing at the Wrong
  version button.
- Switches in wordfinder.json: `"borrow": false`, `"borrow_search": false` (no YouTube search for captions),
  `"borrow_ok": {"sure": 0.8, "some": 0.65}`.
MEASURED (20 hand-timed songs, saved listening, the real fastvoice.py; `tools/voice-tests/loose_eval.py`,
`loose_gate.py`), lines within 0.4 s, plain placement -> loose:
  right words 94.5 -> 96.3 (worst song 76.7 -> 81.2); 8 sung lines missing from the text 82.6 -> 92.0; 8 lines too
  many in the middle 74.9 -> 96.0, at the end 75.0 -> 95.4, 6 at the start 79.1 -> 96.1; first 6 lines missing 83.1
  -> 94.4; 1 word in 7 different 91.6 -> 92.5. Lines that aren't sung: 395 of 434 left out; sung lines left out by
  mistake: 14 of 868. Another song's words: never above 0.46 sure (plain: 0.52).
  The gate: sure >= 0.85 lets through 124 of 140 same-song results, 96.4% of their lines on time, none under 80%.
  Found on the way: with the PLAIN placement a result can look sure and still have 1 line in 8 more than 5 s out when
  the text is another version's, and dropping barely-heard lines then re-placing made it worse (`borrow_sure.py`,
  `borrow_repair.py`). That is why the loose placement was built instead of reusing the plain one.
TESTED END TO END (`tools/voice-tests/setup96.py`: a made-up library under the real titles, the real wordfinder.py and
fastvoice.py on real audio, stand-ins for the player, its search, the lyrics site and yt-dlp):
  'In The Air Tonight ... [HD Upgrade]' (no words) fixed from the '2016 Remaster' copy, 55 lines, 100% on time;
  'Nine Ball (Official Audio) Country Music' (no words) fixed from 'Zach Bryan - Nine Ball', 96%; on-time-but-poor
  words fixed from the lyrics site (the bracket dropped), 98%; a video starting 45 s into the record fixed with its
  own words, 4 unsung lines left out, 92%; a right-length song 3 s off fixed, 92%; a "karaoke version" holding
  another song's words refused (19% sure); a passing song untouched (file not rewritten, also when asked by hand);
  captions found on another upload through the search (talent-show upload skipped) and placed at 76% -> "has words
  now"; own words at 76% on a song merely "unclear" -> left alone, on a song known off -> replaced, still failing;
  nothing anywhere -> listed. Also: a singer getting in line stops the run in 5 s and it starts over later; the
  lyrics site down -> what's on the PC is still tried and the rest gets a second look; the helper with the new tool
  does the placing; a helper with version 95's tool is noticed and bypassed; undo and retry by hand; the app box in
  real Chrome. No tracebacks.
NOT TESTED / NOT KNOWN: the real PC and Windows; the real lyrics site and real YouTube captions and search; the
gaming PC's graphics card with the loose placement; and above all HOW SURE REAL SONGS COME OUT. The bar (85%) was set on
clean test recordings where right words score 0.96 in the middle. Real records with dense production may land
lower; each song's number is in the couldn't-fix list so the bar can be moved on evidence (see the first item).
(d) SONGS, what could be found without the PC: nothing in their `.fast.json` could be read from here. From the code,
a right-length song whose voice timing "didn't settle" was most likely refused for sure < 0.6 or for too few lines
agreeing with the lyric site's shape (`voice_merge`, which trusts the rough timing). The loose placement depends on
neither, and gets each of them another go with its own words; the result per song will be on the list. Not built for
(d): swapping to the album-audio upload (the careful review's `push_until_ok` already asks for other uploads).
NOT BUILT from the brief: step 4 (a cover written down by listening). `hear_one` on the song's own singing remains the
last resort; a cover's heard words would be no better than that. No helper video is ever downloaded, so there was
nothing to keep out of the library or delete.
IDEA, not done: the loose placement beat the plain one even with the right words (96.3 vs 94.5). It could become the
normal fast voice timing for every sing-along; that needs its own test against the PC's label-captioned songs first.

## Next (recommended to Andrew)
000. **As of Dec 11, 6:30 pm the current list is the "SECOND CHAT CLOSED" item at the top of this file** (confirm
    versions 89 to 92 on the PC, the 80/8080 firewall question, then the lyrics work). The older items below are
    kept for their detail.
00. **Confirm fast voice timing on the PC (item 21)**: is it running, how many seconds a song, did it pass its own
    test against the label's captions, and does Andrew's ear agree on 5 songs it fixed. Then decide the RunPod plan.
0. **(A first version of this was built and switched on Dec 11, 7:30 am; what's left is at the bottom of `TASK-voice-timing.md`.) With Andrew, at higher effort: the full brief is `TASK-voice-timing.md`.** Andrew will switch Fable 5.2 from medium to extra effort
   for this one conversation, then back. Start by reminding him to switch it. The job: read the voice timing scores
   (`localhost:5556/status?voice=1`: voice timing vs label captions, next to today's way on the same songs) and
   decide (a) when voice timing overrides captions / the karaoke version / the lyrics site, (b) the per-line
   "letters heard" cut-off for trusting a line, (c) why each still-failing song fails and what to do per kind.
   Then wire it in (use the saved `words-cache/voice/*.json`, word-by-word fill from `words`) and add the guest
   page's "ready / karaoke only" label.
1. **Line-by-line listening for sing-alongs.** Vosk is installed on the PC but unused. Isolate the singer (middle of the mix, voice range), recognize sung words with times, match to the lyrics, place every line where it's sung, grade on-time from that, run overnight on every sing-along, redo failures. Tonight's check only catches a constant offset.
2. Confirm on real hardware: v56 installed; Plastic Cigarette redone ("words are off" on its Music tab report card); TV crawl, countdown and version label look right.
3. Still open: karaoke PC's real address in eero + reservation; PC time zone to Eastern (was Pacific); Autologon after restart.

## Testing notes
- Sim: `python3 ticker.py --sim --demo --port 8099`; guest demo `play.html#demo-pc`; Playwright with `/usr/bin/google-chrome`.
- Live checks via the built-in browser on Andrew's laptop (karaoke.local:5555 / :5556, 192.168.5.0); karaoke.local asks approval each time.
- No force-push (blocked). Andrew types passwords himself. Never forward router ports.
- The claude.ai project is full: put new notes here in the repo.

## v126: the game in the corner (Dec 15)
- Andrew: "Picture in Picture of YouTube tv or prime video or Netflix ... small picture of the game in the corner". The TV can only show one input, so the PC shows the game itself: a second Edge window (`--app`, its own profile `corner-browser` so sign-ins stay) with its frame removed, kept TOPMOST over the kiosk TV page in a corner.
- barkaoke.py: `CORNER` (saved in corner.json), `CORNER_SITES` (YouTube TV, ESPN, Prime, Netflix, Peacock, YouTube), `corner_open/kill/rect/hwnd/place/set/view`, `corner_loop` (re-places every 4 s, reopens if closed while on). Routes GET/POST `/api/corner` {on, site, url (https only), spot tl/tr/bl/br, size s/m/l, sound, big}.
- Sound: muted with `--mute-audio` unless "Game sound" is on; changing sound/site/link reopens the window. "big" puts it 70% wide in the middle and brings it forward so Andrew can sign in / pick the game with the PC's mouse and keyboard (Claude never handles the sign-in).
- Ticker: action `pc_corner` passes through; the owner app's Music tab has the "📺 Game in the corner" card (karaoke / music-video modes, not on Karaoke Go).
- Not yet seen on the real PC: that the window is found by its process id (Edge started fresh with its own profile) and stays above the kiosk.

## v127: game in the corner, second go (Dec 15, 4 pm)
- v126 on the real PC: the window opened (YouTube TV icon in the taskbar) but stayed BEHIND the TV page. Andrew: "It's like there but doesn't go in front of karaoke site". Cause not known from afar, so 127 both hardens it and reports on itself.
- Placing rewritten (`win_api` with exact argument types, `browser_windows`, `corner_window`, `kiosk_window`, `corner_place`): the window is found by process (falls back to asking Windows which Edge uses the `corner-browser` profile), made always-on-top, and if the TV page's window (title starts "Bar Karaoke") still sits above it, it is tied to that window as its owner so it must be in front. Re-checked every 2 s (every 0.25 s for the first 15 s after opening); only touches the window when something is off.
- No frame: opens with `--start-fullscreen` and is shrunk from outside; if it still has a title bar, one F11 press (after 4 s), then the frame is stripped the Windows way (after 9 s).
- **Read `http://localhost:5555/api/corner` → "win"** to see what it found: found / title / framed / was{rect, top, above} / want / kiosk / kiosk_top / moved / err / tied / above / top. Also logged to player.log as "corner window:".
- Channels from the phone: `favs` (named links, `fav_add` / `fav_del`), `title` (the window's title = what's showing), and `POST /api/corner/input` {dx, dy, click, scroll, key} = the phone as the PC's mouse, only while the window is "big".
- NOT inside tv.html and no remote-debugging port, on purpose: YouTube TV / Netflix / Prime refuse to load inside another page, and Google refuses sign-in in a browser with a debugging port.
- New `POST /api/update_now`: leaves `update-now.txt` and tries to start the "Karaoke PC sync" task (the player has no admin rights, so starting may be refused; the note is then picked up at the next 15-minute check). Lets a chat install a fix without Andrew walking to the PC.
- All of this was only run against a pretend desktop (window logic) and a practice browser (the app). Not yet seen on the real PC.

## v128: game in the corner, third go (Dec 15, 4:15 pm)
- v127 on the real PC: in front now, but FULL SCREEN over the karaoke ("It's just full screen over karaoke"). The PC's own report showed why: every 2 s the window was back at 0,0,1920,1080. A full-screen Edge window can't be shrunk from outside (Chromium throws the asked size away while it is full screen). So `--start-fullscreen`, the F11 press and the frame stripping are all gone.
- Now: a normal `--app` window, CUT to the web page inside it. `content_rect()` finds Edge's child window that sits exactly over the page (class `Chrome_RenderWidgetHostHWND`); `corner_place()` positions the window so that part lands on the corner and cuts the rest (Edge's own title bar, the borders) away with a window region (`SetWindowRgn`). If Edge won't go as small as asked, its own smallest size is kept, still tucked into the corner (`CORNER_FIT`).
- "win" in `/api/corner` now has: ins (how far the page sits inside the window), was.pic / pic / want (the picture's place), cut, fit, above, top, tied.
- New `GET /api/corner/shot` (`?zoom=1` = full size around the game window): a PNG of the PC's screen, answered ONLY to a browser on the PC itself (127.0.0.1). For checking the look from a chat through the PC's built-in browser.
- Claude switched the game window off at 4:12 pm while fixing (it was covering the karaoke).

## The PC got a stale file under a new number (Dec 15, 4:20 pm) — READ THIS before pushing a PC update
- v128 was pushed at 4:16 pm and installed at 4:17 (Update Karaoke). The PC then said "128" but was still running 127's barkaoke.py: `raw.githubusercontent.com/.../main/...` hands out the OLD copy of a file for up to 5 minutes after a push, and the `?t=` on the address does not stop it. Because the number already says 128, the PC never asks again.
- Fixed from the next update on: apply.ps1 asks GitHub which commit main is at (`api.github.com/repos/callis11/barkaoke/git/ref/heads/main`) and takes every file of this repo from that commit (`$REF`); sync.ps1 fetches apply.ps1 the same way. Falls back to main if GitHub won't answer.
- `/api/info` now has `"code"`: the first 10 of the sha1 of the barkaoke.py that is really running. Compare with `sha1sum karaoke-pc/barkaoke.py | cut -c1-10` to be sure an update truly arrived.
- Until both PCs have run this apply.ps1 once: push the code FIRST, wait 6 minutes, and only then bump pc-version.txt (done that way for 129).
- 129 pushed 4:27 pm (code first at 4:21, number 6 minutes later). Its barkaoke.py is code `62a1a0775b`. At 4:28 the basement PC still ran 127's code under the number 128 and someone was singing, so no "update now" note was left: it installs at the first 15-minute check that finds the PC free, or when Andrew presses Update Karaoke. The game window is switched OFF. Still to do once 129 is in: switch it on when nobody is singing, read `/api/corner` → win, look at `/api/corner/shot?zoom=1`.

## v130: game in the corner, getting the frame off (Dec 15, 4:47 pm)
- 129 really arrived (code 62a1a0775b) and was looked at through `/api/corner/shot`: the picture sits exactly where asked (top left, 480x270, in front, `ins` = 11/45/10/10, the TV is at 150% scaling). Two things wrong: (1) the cut removes Edge's own drawing, but WINDOWS still paints the title bar's pale background and a dark border around the window outside the cut; (2) the game window keeps the keyboard, so Windows shows its taskbar across the bottom of the TV.
- 130: `CORNER_RECIPE` = how the window is dressed, as settings: `dwm` (DwmSetWindowAttribute lines; default 2=1 Windows' frame drawing off, 33=1 square corners, 34=no border), `margins`, `strip`, `cut`, `pad`, `refocus`. `corner_dress()` applies the once-per-window part; `to_front()` hands the keyboard back to the TV page when the game window has it and isn't "big".
- **Tune it live, no new version needed**: from a browser on the PC itself, `POST /api/corner/recipe` with any of those keys (`{"reset":true}` = back to the defaults, `"reopen":true` = open the window afresh). It is saved in corner.json. Then look with `/api/corner/shot?zoom=1`. Once the right recipe is known, put it in `CORNER_RECIPE` as the default.
- "win" also reports: win (window rectangle), frame (what Windows calls the visible frame), dwm (Windows' answer to each line, 0 = fine), rgn, style, ex, front, refocus.
- sync.ps1 and update-now.ps1 now read the version number from the exact commit too, so the Update button can't say "already up to date" from a stale copy.

## Game in the corner WORKS on the basement PC (Dec 15, 5 pm, v130)
- Looked at on the real screen through `/api/corner/shot`: clean picture, nothing around it, in front of the karaoke page, taskbar gone (the TV page gets the keyboard back), right place in every corner / size tried, "big" centres it and the phone-mouse calls are accepted (pointer movement itself not seen: the snapshot doesn't show the pointer).
- The recipe that does it: `dwm` 2=1, 38=1, 33=1, 34=0xFFFFFFFE, plus the cut. 130's default lacked 38=1 (the whole window rectangle was painted pale), so it was set on the PC with `/api/corner/recipe` and is saved in its corner.json. **The code default now has it too, but pc-version.txt was NOT bumped for that** (no reason to restart the player mid-evening): it rides along with the next version, and the saved try-out is then dropped by itself at start-up.
- Things seen, not done: at 150% screen scaling the small picture is only 320x180 web pixels (fine for video, cramped for menus: pick the game in "big"). Each corner covers something of the karaoke page (top left: the song / singer banner; top right: the QR card; bottom corners: the ends of long lyric lines). Idea offered to Andrew: let tv.html move its banner / QR out of the way when the game window is on.
- In a hidden browser pane `img.decode()` can hang; read the snapshot with `createImageBitmap(await (await fetch(url)).blob())` instead.

## v131: the karaoke page makes room for the game picture (Dec 15, 5:15 pm)
- Andrew: "youtube works ... top left will be where it sits. Can we move the open mic and song when tv is in that corner maybe under it" and "I like it in the corner if tv off or different location".
- `corner_tv()` → `tv_state()["game"]`: where the picture sits on the page (`spot`, and its `l/t/r/b` edges in vw), or None when it's off, not found yet, or big.
- tv.html `game(st.game)` sets `body.game-tl/tr/bl/br` and `--gl/--gt/--gr/--gb`. Top left: the name card (`.now`) and the score strip go right under the picture. Top right: the up-next / join-code card does. The "is up next" banner squeezes between. Bottom corners: the words move into the room beside the picture. With the game off or elsewhere, every card is where it always was.
- Tried in a practice browser with a pretend picture in each corner and size: nothing overlaps. Not yet seen on the real TV.
- Also carries the recipe default from the entry above (2, 38, 33, 34).
- 5:25 pm: 131 is on the basement PC (code 9c41043ba2) and was looked at through `/api/corner/shot`: game picture top left, clean; the OPEN MIC / song card sits right under it; QR card and words where they were. (While the player restarts for an update, localhost:5555 refuses for about a minute: that is not a crash.)

## v132: Jukebox on the PC quiets the karaoke and brings Spotify up (Dec 15, 8:10 pm)
- Andrew: "Should jukebox pc close karaoke and show the Spotify app". Before: tapping 💻 Jukebox on the PC left the open mic's current song playing over Spotify until it ended, and the TV page stayed in front.
- `jukebox_pc(on)` / `POST /api/jukebox {"on"}`: on = end an OPEN MIC song at once (a singer's song is left alone), reset `ticker_asked` so the open mic waits, bring the Spotify app's window to the front maximised (opens it with `spotify:` if not running or only in the tray). off = the TV page (kiosk) back in front.
- Ticker: action `pc_jukebox`; the app's tiles call it (Jukebox on the PC = on; Karaoke on the TV / on the ticker = off).
- The game-in-the-corner window stays on top of Spotify too.

## v133: the PC remote page (Dec 15, 8:40 pm)
- Andrew: "keyboard and mouse access to karaoke pc from my phone or iPad". His iPad mini 2 stops at iOS 12 (Chrome Remote Desktop needs 14+; Microsoft's Remote Desktop would lock the PC's screen = the TV).
- New page **`http://192.168.4.100:5555/remote`** (`remote.html`, downloaded by apply.ps1): touch pad (one finger move / tap click, two fingers tap right-click / slide scroll), click / double / right, scroll, text box with "Enter after" (types any letters via SendInput unicode), keys (⌫ Tab Enter Space arrows Esc F11), Switch app (Alt+Tab), Reload, pointer speed. Written for iOS 12 Safari: no `??`, `?.`, arrow functions, template strings or pointer events (checked by a script).
- `remote_input()` / `POST /api/input` (home network / Tailscale / this PC only: `lan_caller`): dx/dy, click left/right/double, scroll, hscroll, key (REMOTE_KEYS), combo (REMOTE_COMBOS), text, enter. Always allowed (no "big" needed). `corner_input` now just calls it, so the game card's pad also works when the window is small.
- Tried as an iPad mini in a practice browser with real touch events: moves, tap, two-finger tap/scroll, typing, keys all arrive. Not yet on the real PC.
- v134 (8:50 pm): tv.html had `??` too; replaced with `nn()` (old-browser safe, same as the ticker app).
- v135 (8:45 pm): back to karaoke after Jukebox on the PC left Spotify on top (v134 answered tv_page false: Windows refused the focus change). Now Spotify's window is MINIMISED, plus an Alt tap before each SetForegroundWindow (lets a background program pick the front window). Answers spotify_minimised / tv_page_found / tv_page.
- v136 (8:50 pm): Andrew: the remote's mouse didn't move on iPhone or iPad. /api/input answered ok, so either the relative mouse_event went nowhere or the pointer was hidden by tv.html's cursor:none. Now: moves use SetCursorPos (absolute, kept on screen) and the answer says "at" (pointer position) to check from afar; tv.html shows the pointer while it moves and hides it 3 s after.
- v137 (8:55 pm): the remote's pad scrolled the page instead of moving the mouse on iPhone / iPad ("Just move app screen up and down"). Touch listeners are now {passive: false} and the whole page's touchmove is blocked while a finger is on the pad (iOS 12 has no touch-action).
- v138 (10:35 pm): remote page's pad smaller (34vh, 170–300 px): Andrew "mouse pad huge".
- v139 (10:50 pm): Prime Video opens https://www.primevideo.com/ (the amazon.com/gp/video address looked like the Amazon shop). Seen on the real PC: Prime Video's own page, asking to sign in.
- v140 (11 pm): Andrew: "Game mute and game unmute reset game on corner". Sound on/off reopened the window (with/without `--mute-audio`), which reloads the service's start page. Now the window is never launched muted; `corner_sound()` mutes / unmutes every Windows sound session (pycaw) of a process whose command line has `corner-browser` (Edge's audio helper carries the profile folder), run by `corner_loop` every tick since a session only appears once the page makes sound. `/api/corner` win → `snd` {sessions, changed, muted}. **Check on the real PC that sessions > 0 and the game is silent when muted** — if Edge's audio process doesn't carry the profile folder, sessions stays 0 and the game would be heard.
- 11:07 pm: v140 checked on the real PC: game window's sound session found (sessions 1) and muted while "sound" is off. Muting no longer reopens the window.

## Karaoke Go and the game in the corner: question only, NOTHING BUILT (Dec 15, 11:55 pm)
- Andrew asked two things, "just asking, don't do yet": (1) does Karaoke Go just work at a new house, and (2) could Karaoke Go show the game in the corner at a new location, and can that PC handle it.
- (1) Told him: no fixed addresses are involved. It reaches home over Tailscale by name, and guests use the QR code on the TV, which shows whatever address the house's router gives it. The one manual step is joining that house's Wi-Fi (keyboard the first time at each house, see `TRAVEL.md`). A travel router or phone hotspot would make even that automatic. The bar's own controls (Fire TV switching, ticker, "Karaoke on TV") stay at home.
- (2) The game-in-the-corner code (v126-v140) is plain Windows + Edge, so it would run on Karaoke Go, but the owner app hides the card there and it has never been tried on that PC. **Hardware concern:** Karaoke Go is the Z83-V (Atom x5-Z8350, 4 GB). Playing a karaoke video in the kiosk page AND a streaming service in a second Edge window at once is likely to stutter. Intel says the chip decodes VP9 up to 1080p30 in hardware, but users report YouTube VP9 stuttering on it in browsers, and 4 GB is tight for two Edge processes plus the player. Told Andrew: "maybe, at low quality; not tested".
- If he wants it: (a) show the corner card on a traveller too; (b) try it on Karaoke Go with the corner stream at a low quality (the picture is only ~320x180 anyway) and read CPU / dropped frames; (c) if it stutters, the honest fix is a newer mini PC (Intel N100 class, 8-16 GB) as the traveller. The game source at a friend's house would be Andrew's own streaming sign-in over their internet; a capture card from their cable box was mentioned and is unreliable (copy protection often gives a black picture).

## v141: Karaoke Go gets the game in the corner and the PC remote (Dec 15, 11:58 pm)
- Andrew: "I want to stream like I am doing on the karaoke pc", then "clone corner and mouse keyboard in karaoke go admin page". The corner code (v126-v140) needed no change to run on a traveller; the app hid the card there.
- barkaoke.py: on a traveller (`HOME` set) the corner starts small and top left (`spot` tl, `size` s) unless corner.json says otherwise. A small window also makes YouTube TV etc. pick a lighter stream, which the Atom needs.
- bar-ticker (its HANDOFF has it): the 📺 card and ⌨️ Karaoke PC remote now show on the stand-in / Karaoke Go's admin page; the remote opens this PC's own :5555/remote. This version makes the PC fetch those pages.
- Code pushed 11:59 pm (barkaoke.py code `256991ac48`), number 141 bumped 6 minutes later.
- Tested: practice browser only. NOT seen on Karaoke Go. First check there: two videos at once on the Atom (watch for stutter; `/api/corner` win), Edge present and signed in to the streaming service (first sign-in with the PC's keyboard or the remote's typing box), and that the phone at the friend's house reaches port 5555 (firewall rule LocalSubnet).
- Open, not built: /api/corner, /remote and /api/input have no PIN (lan_caller only), so on a friend's Wi-Fi anyone there who knows the address could use them.

## v142: Wi-Fi from the phone + "No Wi-Fi" on the TV, for Karaoke Go (Dec 16, 12:15 am)
- Andrew: "If I turn on karaoke go and has no wifi can you make it so I can find new network and add password?" Plan he said yes to: Karaoke Go knows his iPhone hotspot (joined ONCE, he types that password), joins it by itself anywhere; on the admin page's 📶 Wi-Fi card he picks the house's Wi-Fi and types its password; the TV says what to do when there's no network.
- barkaoke.py "Wi-Fi from the phone": `wifi_cmd` (netsh wlan), `wifi_now` (show interfaces), `wifi_known` (show profiles), `wifi_scan` (show networks mode=bssid; strongest BSSID per name), `online_now` (any address that isn't 127 / 169.254 / Tailscale 100.64-127), `wifi_profile` (WLAN profile XML: WPA2PSK AES, WPA3SAE if WPA3-only, open; connectionMode auto), `wifi_join` (answers first, switches 2 s later; profile file written next to barkaoke.py and deleted at once; waits 30 s; on failure removes the new profile and reconnects to the network it was on, so the phone can read why in `last`). The password is never logged.
- Routes: `GET /api/wifi` (`?scan=1`; lan_caller); `POST /api/wifi` {scan} / {join, password}: **127.0.0.1 only** (= through the stand-in's admin-PIN app). `tv_state()["net"]` = `wifi_tv()` on a traveller only ({online, ssid, busy}, looked at every 10 s in the background). tv.html `#noNet`: red box at the bottom, "No Wi-Fi here yet. Turn on Andrew's iPhone hotspot...".
- apply.ps1 also downloads bar-ticker's ipad.html / ipad-play.html (+ manifests): Andrew's iPad mini 2 (iOS 12) is a guest on Karaoke Go too.
- Tested here: the Wi-Fi functions against pretend netsh output (list order, open/known/on, 8-63 check, wrong password -> profile removed + back on the hotspot + message, right password -> joined, open network, SSID hex, XML escaping, temp file gone); the card in a practice browser. NOT tested: real Windows netsh (English output assumed; on Windows 11 24H2 the network list needs Location turned on, Win10 should not), the TV notice on a real TV, apply.ps1 run by PowerShell (tree-sitter check passes).
- **Andrew's one-time step at home:** turn on the iPhone hotspot near Karaoke Go, 📶 Wi-Fi -> pick the hotspot, type its password (Karaoke Go moves to it), then pick the eero again from the card (it's known, no password). The "test at a fake friend's house" plan given to him: Karaoke Go + a guest phone (his old iPad) on the hotspot; QR, a new song pulled from home, game in the corner, remote.
- **v142 also: KARAOKE WENT SILENT AFTER 141 (Andrew, 12:11-12:16 am Dec 16: "Last update lost song from pc", "I have game sound but not karaoke", "Was working on v140", "Can't hear it, not like off from word").** Nothing in 141 touches sound on a home PC (its only player change is the traveller's corner default), but installing it restarted the player and with it the TV page's browser. Likely cause, NOT seen on the PC: Windows remembers a mute per program, the game window and the TV page are both msedge.exe, and v140 mutes the game's sound session; after the restart the TV page's fresh session came up with that remembered mute and nothing ever un-muted it. Fix: `corner_sound()` now also takes the mute off every Edge / Chrome sound session that is NOT the game's ("freed" in `/api/corner` win → snd, and a player.log line "sound: the TV page's browser was muted in Windows' own mixer"), and `corner_loop` runs it every 10 s while the game is off too. A muted browser it doesn't know yet makes it ask Windows for the game's processes again first, so the game's own helper is not un-muted by mistake.
- Tested against pretend sound sessions (tonight's case, game muted + TV page muted, all fine, game off, helper not known yet, Spotify left alone). **If karaoke is still silent on 142: read `/api/corner` → win.snd.freed and player.log for that line; if freed stays 0 the cause is something else** (next suspects: Windows' default output device, the sound tune in tv.html, the TV page's own volume).
- The number 142 was bumped together with this code (12:35 am), not after a 6-minute wait: the basement PC has taken files by exact commit since 129, and Karaoke Go either has too or is switched off until the 5 minutes are long past.

## v143: game heard while "muted" on Karaoke Go (Dec 16, 12:50 am)
- Andrew: "Karaoke go shows game on corner as mute but hear the game". Most likely: on Karaoke Go the game's sound helper process doesn't carry `corner-browser` on its command line, so `corner_sound` didn't know it was the game's, and v142's "free any other muted browser" rule then UNMUTED it.
- New `corner_family()`: every Edge / Chrome process descended from the corner browser (parent process ids). The game's pids are now `procs_like("corner-browser") | corner_family()` wherever corner_sound refreshes them. Tested against pretend process lists only; Karaoke Go wasn't reachable from here (karaoke.local didn't answer at 12:42 am).

## v144: Karaoke Go keeps its songs on its D: drive (Dec 16, 1 am)
- Andrew: Karaoke Go's C: is only 56 GB (under 20 GB free with song copies); he put a 250 GB card in; "change this karaoke go to copy to the D drive now and not the C drive so we leave the C drive just for processing". Also asked about streaming instead of downloading: told him downloading stays (home works out the word timing from the file; the Atom would struggle decoding a YouTube stream plus the game corner).
- `songs_drive()` / `songs_to_drive()` run at start-up BEFORE the songs folder is used, on a traveller only (travel.json has "home") and only when travel.json has no "songs" of its own: the first D:..H: drive (removable or fixed) of 30 GB+ → songs folder `<drive>:\karaoke-songs`. First start: robocopy /E /MOVE of the old folder (only if it fits with 3 GB to spare), then library.json / library.bak.json file paths rewritten to the new folder. `/api/info` → `songs_move` says what happened. The basement PC is untouched (no "home").
- **The first start after this update is slow on Karaoke Go** (moving ~20-30 GB to the card can take 10-20 min; the TV page waits). If the card is pulled out later, C: is used again and songs re-copy from home as picked.
- Tested with a pretend card (paths rewritten, files moved). Not on the real Karaoke Go.
- v145 (1:05 am): Karaoke Go's admin card: On/Off worked but the highlight never changed. On the Atom, closing/opening Edge and asking Windows about processes took longer than the ticker waited (30 s), partly because corner_sound's slow lookups ran inside CORNER_LOCK. Now corner_set saves the setting and answers at once; `corner_apply()` does the window work on its own thread; corner_loop runs corner_sound outside the lock. The app looks again 6 s after a tap.
- v146 (1:10 am): Andrew: the Update Karaoke window's summary didn't make sense after the songs moved off C:. The summary now shows where songs are kept and the free space THERE, C:'s free space separately (`c_free_gb` in /api/info), any songs_move note, and while the player is still moving songs (robocopy with karaoke-songs running) it says so instead of "NOT answering".
- v147 (1:30 am): Karaoke Go can't be reached from a chat (karaoke.local doesn't answer), so it now reports to home every 4 s with its line: `travel_diag()` (version, code, its IP addresses, songs folder + free space on it and on C:, songs_move, and the game corner's on/sound/title/snd/snd_err/pids). Home keeps it as REMOTE["diag"] (+ seen_from = the address it called from) and shows it in /api/info as **`traveller_diag`**. Read it on the bar PC: http://localhost:5555/api/info. At 1:25 am Andrew still heard the game on Karaoke Go while "muted" (it may not have had 143 yet).
- v148 (1:35 am): reached Karaoke Go at **192.168.4.90** (on SpartanHouse; it was on 146, songs on D:\karaoke-songs, 244 GB free there, C: 21.6 GB). Its game was heard while muted: corner_sound saw sessions 0, freed 0 = no sound session of the game found at all. pycaw's GetAllSessions only looks at the DEFAULT output; new `sound_sessions()` walks every active output (IMMDeviceEnumerator → IAudioSessionManager2 per device). /api/corner now has `sound_look` {at, snd, all: [[pid, name, device]…], pids, all_err} to see what Windows lists.
- v149 (1:50 am): on a traveller the game-sound check runs every 6 s (not 2), re-asks Windows for the game's processes every 90 s (not 30) and at most every 30 s for an unknown muted browser: each PowerShell process lookup costs the Atom seconds of CPU, and Andrew found Karaoke Go's admin app sluggish.
- v150 (2 am): lighter Karaoke Go (traveller only; bar PC unchanged): both Edge windows start with `LIGHT_EDGE` (no extensions / sync / background networking / component updates / default apps / pings / crash reports); tv.html redraws the words 10x a second instead of 20 when `st.net` is present (sent only to a traveller). With the bar-ticker change the stand-in no longer does LED-word work.
- v151 (2 am): `quiet_now()` / `POST /api/quiet`: music off from the app ends the open mic's song at once and resets ticker_asked (a singer's song is left alone). Andrew: "No music ... had a huge delay before it finally stopped".

## OPEN ITEMS as of Dec 16, 2 am (this chat)
- **Karaoke Go (192.168.4.90, on SpartanHouse) is on 146**, songs already on D:\karaoke-songs (244 GB free; C: 21.6 GB). Andrew will press Update Karaoke tomorrow to get 151. Then check from the bar PC's browser (http://192.168.4.90:5555/api/corner → `sound_look` / `win.snd`): the game (Prime / YouTube TV) must be SILENT while "Game muted". Tonight its sound got through (no session of the game found on 146); 148's `sound_sessions()` looks on every output. Workaround he has: Windows volume mixer.
- Also on Karaoke Go after 150/151: does tapping feel quicker (LIGHT_EDGE, calmer words redraw, stand-in without LED-word work), and does the game card's highlight follow taps (145)?
- **Waiting on Andrew's OK (NOT done, system settings):** Windows speed-ups on Karaoke Go only, applied by apply.ps1 on a traveller: power plan High performance, Windows Search indexing off (WSearch), SysMain off, visual effects best performance, background apps off. All reversible.
- Bar PC: 151 brings instant stop for 🔇 No music / 🌙 Closing time (`/api/quiet`). Bar PC game mute confirmed working on 140.
- Not built, noted earlier: /api/corner, /remote, /api/input have no PIN (home network / Tailscale only).

## Karaoke Go travel kit and checks still to do (added 2 am Dec 16, from the chat that built 141/142)
- **Mic box, NOT bought (Andrew deciding):** Rybozen wireless mic mixer, about $50 on Amazon: 2 wireless mics, HDMI IN / HDMI OUT / AUX IN / AUX OUT, 5V 1A USB power. Plan: Karaoke Go HDMI -> box HDMI IN, box HDMI OUT -> TV (long cable), box powered from Karaoke Go's USB (blue USB 3 port; if the mics cut out or it resets, the port is too weak and it needs a phone charger). Goal: one wall plug + one TV cable. On Karaoke Go's admin page set the sound to HDMI.
  - Risks told to Andrew: voice lag depends on the TV (reviews split; fix = box AUX OUT into the house's soundbar, and TV Game mode); unknown whether the game-in-the-corner stream passes through it (reviewers say Apple TV and Fire Stick pass); one review had only one of the two mics pairing. Advice: buy from Amazon, test at home on day one (both mics, a song, the game in the corner), return if it lags or blocks the game. Fallback: his current mic setup into the house's soundbar (he knows there's a soundbar and another speaker there).
  - Travel bag if he keeps it: box, both mics, spare AA batteries, 2 HDMI cables, USB charger, 3.5 mm aux cable.
- **Fake friend's-house test (Andrew said he'll do it):** Karaoke Go on his iPhone hotspot (also the one-time hotspot join from the v142 section), his old iPad as the guest on the hotspot: QR code, pick a song Karaoke Go doesn't have yet (pulled from home over Tailscale), game in the corner, the ⌨️ remote, the 📶 Wi-Fi card (switch to a network and back).
- **Guest phones:** play.html's scripts parse as ES2019 (checked with acorn; it has its own `nn()` in place of `??`), so it should run on iOS 12+ Safari (iPhone 5s and up) and Chrome from 2019 on; NOT tried on real old phones. index.html (admin) needs iOS 13.4+ / a 2020 browser; old iPads use `/ipad`, and as a guest `/ipad-play` (Karaoke Go has those pages from 142 on).
- **Bar PC silent karaoke after 141 (12:11 am Dec 16):** fix shipped in 142 (un-mute every Edge sound session that isn't the game's). Andrew has NOT said whether sound came back. Ask; if not, read `/api/corner` → win.snd.freed and player.log as the v142 section says.

## PLANNED, NOT BUILT: before Karaoke Go travels (Andrew, 2 am Dec 16)
- **No updates while away:** Andrew: "Once we do our final check I don't [want] updates [on] karaoke go when away unless it's a big issue." Plan he was shown: on the home Wi-Fi (SpartanHouse) it updates every 15 min as now; on any other network (friend's Wi-Fi, his hotspot) sync.ps1 skips automatic installs; an "Update now" button on the admin page (and Update Karaoke on its desktop) still installs at once for a big issue. Decided by which Wi-Fi it's on, nothing to remember. Build it as part of the final check below, not before.
- **Final check, at higher effort (Andrew will raise it):** a full review and test of everything on both PCs, then an efficiency pass in every area, keeping in mind they are two very different machines with different jobs: the basement PC (16 GB, does the song prep, word timing, helper from the gaming PC, the ticker beside it) and Karaoke Go (Atom x5-Z8350, 4 GB, plays only, travels, no ticker). Start only once Andrew says things run correctly day to day.
- **Planned, NOT built (Andrew, 2 am Dec 16): no automatic updates on Karaoke Go while away.** Agreed shape: on the home Wi-Fi (SpartanHouse) it updates every 15 min as now; on any other network (incl. his hotspot) sync.ps1 installs nothing by itself; "Update now" on its admin page or Update Karaoke on its desktop still installs for a big issue. Build it before the final check.
- **Planned (Andrew): a full review at higher effort once things feel right** — test every function on both PCs and fix what's found, and look for efficiency everywhere, keeping in mind the two PCs differ a lot: the basement PC (16 GB, does the song prep and word timing, home network, ticker) vs Karaoke Go (Atom x5-Z8350, 4 GB, plays only, travels, stand-in phone pages, game in the corner on a weak chip).

## v152: the TV page / game window come back by themselves after a browser crash (Dec 16, 11:45 am)
- Andrew (photo of Karaoke Go's TV): BOTH the TV page and the game window showed Edge's "This page is having a problem", error STATUS_ACCESS_VIOLATION; "gotten us a couple times now today". Karaoke Go was on 151 (code ec702895ab), songs on D:. Cause not known yet: both Edge instances (separate profiles) failing at once points at something shared: memory on the 4 GB Atom (TV page + a DRM stream) or the graphics driver. 150's LIGHT_EDGE flags are a suspect too (only on Karaoke Go, and these crashes came after it) — if crashes keep happening with memory to spare, try dropping LIGHT_EDGE first.
- `keep_tv()` now also catches a crashed page: the TV page posts to /api/player every 0.5 s; if the TV page's Edge is running but nothing was heard for 60 s, `tv_crashed_fix()` closes every Edge of the `tv-browser` profile, opens the TV page again and reopens the game window if it's on. At most once per 2 min. Logged with memory at that moment.
- So the TV page keeps reporting when covered (Spotify in front etc.) and isn't taken for crashed, the kiosk now starts with --disable-background-timer-throttling / --disable-renderer-backgrounding / --disable-backgrounding-occluded-windows (both PCs).
- `/api/info`: `mem` {total_mb, free_mb, used_pct, browsers_mb} and `tv_fixes` {at, count, last}. Next look at Karaoke Go: if free_mb is low while the game plays, memory is the cause (fix: smaller / lower-quality corner, or the game off on Karaoke Go).
- v153 (11:50 am Dec 16): **game still heard while muted on Karaoke Go (151).** Its /api/corner `sound_look`: Windows listed two Edge sound sessions (pids 11952, 11072), but the game's known pids were only [6500] (the launched browser): the PowerShell lookups (procs_like / corner_family) had found nothing on the Atom, so no session was matched and nothing was muted. New `browser_profile(pid)`: psutil reads the process's and its parents' command lines for `corner-browser` / `tv-browser` (cached per pid, no PowerShell). corner_sound now mutes / unmutes every "corner" session by the setting and never leaves a "tv" session muted; the old pid list stays as a fallback. `sound_look.all` rows now end with the profile found. Tested against tonight's session list (pretend sound objects).
- v154 (12:05 pm Dec 16): Andrew's photo of Karaoke Go (v151): the game was switched OFF but an Edge window was still in the bottom-left corner and two Edge sound sessions were alive. corner_kill used PowerShell to close the corner browser's processes, and PowerShell's process list doesn't come back on the Atom, so the old game window was never closed (then a new one opened on top: two game windows, sound from one the mute never knew). Now: `procs_psutil()` / `kill_profile()` (psutil, a fraction of a second; PowerShell only if psutil is missing) for corner_kill, procs_like, corner_family (psutil children) and tv_crashed_fix; corner_loop closes a stray `corner-browser` every 30 s while the game is off.
- Same photo: the QR code box on Karaoke Go's TV was blank white, and the picture looked cropped at the edges (Windows at 1680x1050 on a 16:9 TV: overscan / wrong resolution). Not fixed yet: asked Andrew.
- v155 (12:10 pm): Karaoke Go's blank white QR box: /api/qr there answers fine (n 25), and tv.html draws it on a canvas, so the canvas drawing failed: added `--disable-accelerated-2d-canvas` to LIGHT_EDGE (traveller only), with the graphics driver also the likely cause of the STATUS_ACCESS_VIOLATION crashes. If the QR is still blank on 155, look at it with a screenshot on Karaoke Go itself.

## v156: Karaoke Go's PC controls only through its PIN app (Dec 16, 1:10 pm)
- Andrew said yes to the PIN (SUGGESTIONS review). `admin_only(h)`: on a traveller (HOME set) these answer only to 127.0.0.1, i.e. Karaoke Go's own stand-in app, which demands the admin PIN first: POST /api/input, /api/corner/input, /api/corner, /api/jukebox, /api/quiet, /api/update_now, /api/audio, and GET /remote. Everyone else gets 403. GET /api/info, /api/corner, /api/state stay readable (for checking from a chat). The bar PC (no "home") is unchanged.
- The stand-in (bar-ticker) serves /remote and passes /api/input through after the PIN; its health line reads `pc_info`.
- 12:54 pm check of Karaoke Go on 155: game window found and **muted (sessions 1)**, TV page's session told apart ("tv"); memory 1.4 GB free of 4.2 GB with the game on (browsers 1.3 GB); screen still 1680x1050 (Andrew asked to set the recommended resolution).
- v157 (3:15 pm Dec 16): Karaoke Go: "YouTube keeps asking me about my location". `corner_allow_location()` writes geolocation = allow (setting 1) for tv.youtube.com, youtube, espn, peacock, primevideo, netflix into corner-browser/Default/Preferences while the game window is closed (before each open). Windows' own Location setting must be ON on that PC too (asked Andrew). He also asked why the browsers look 'private': they are their own separate profiles on purpose (sign-ins kept), not InPrivate. Mouse trouble on Karaoke Go not reproduced from here (the browser pane couldn't reach :8080 this time).
- v158 (8:30 pm Dec 16): `spotify_mute()`: jukebox_pc(off) (the karaoke tiles) mutes the Spotify app's sound session(s), jukebox_pc(on) unmutes. Backstop for Spotify playing on under the karaoke. Note: Spotify started by hand on the PC after a karaoke tile stays silent until the Jukebox on the PC tile is tapped.
- v159 (11:25 pm Dec 16): Andrew: from the PC's 3.5 mm into the new mixer only ONE speaker plays (Karaoke on the ticker), changing cords didn't help. `audio_view()` (GET /api/audio, which the app reads every 20 s) now reports `channels` (left/right volume of the current output), `mono` (Windows Mono audio) and evens out a balance that's off to one side (logs it, `balance_fixed`). If channels are even and it's still one speaker, it's the mixer input (one side of a stereo pair / pan) or the PC's jack.
- Dec 16, 11:45 pm: the one-speaker problem was a cable, not the PC: the mixer came with a 4-band (TRRS) 3.5 mm cord that he'd used for the TV; a plain cord from the mixer to the receiver carried one side. Swapped, all speakers work. v159's balance report / evening stays (harmless).
- **New Karaoke Go PC ORDERED (Andrew, 1:26 am Dec 17):** used eBay mini PC, $90: Intel Core i5-6500T (4 cores, HD Graphics 530), 8 GB DDR4, 500 GB SSD, Wi-Fi + Bluetooth, charger included (likely HP EliteDesk 800 G2 Mini: DisplayPort + VGA, NO HDMI -> Andrew has a DisplayPort-to-HDMI cable; 19.5V 65W 7.4 mm HP charger). Windows: expect the HP firmware Pro key to activate; 6th-gen CPU is not on Windows 11's list (Win10 runs our stack; Win11 only via the requirements workaround). It replaces the Z83-V (Atom x5-Z8350, 4 GB) as the traveller: set it up like Karaoke Go (TRAVEL.md), songs to D:\karaoke-songs or its own SSD, then the hotspot test. Its much faster chip should end the game-in-the-corner stutter worries; the v149/v150 "light" settings for the Atom can be revisited in the full review.
