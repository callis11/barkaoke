# Job: make the code private without stopping anything

Andrew, Dec 12, 2026: "We have put a lot of work into this and a lot of other apps. If I wanted to make them private.
What would I do and could you still update." Then: "Once all done, I'll pay for Pro to get code private but keep sites
going." At 9:05 am: "The account is now pro." He was away from home that morning, so nothing on the devices could be
checked or typed in. At 9:10 am, after hearing what follows: **"Want all repositories code private. But sites open."**
So the goal is settled: barkaoke, bar-ticker AND parlay-lab private, every website still open to everyone.
**Nothing has been made private yet. Do not flip a repository before its steps below are done.**

## What was found (Dec 12, looked up and read, not guessed)

1. **Three devices download without a login.** Flip today and all three stop updating (they keep running):
   - Karaoke PC: `sync.ps1` (the version number and `apply.ps1`), `apply.ps1` (every program file here, plus
     `ticker.py`, `pictures.py`, the two phone pages, icons and fonts from bar-ticker), `update-now.ps1`.
   - Gaming PC: `helper-run.ps1` (bar-ticker's frozen `fastvoice.py`), then `fastvoice.py` itself (this repository's
     copy and its version number).
   - Ticker (Pi): `git pull` of bar-ticker every 2 minutes (`pi/update.sh`), and `ticker.py` reads
     `alerts/alerts.ticker` by its raw address.
2. **bar-ticker's website publishes the whole repository.** GitHub Pages serves it from the top folder: the address
   `callis11.github.io/bar-ticker/ticker.py` hands the program to anyone (checked Dec 12: a file came back, not a
   "not found" page). Making the repository private does not change that. The site is needed for the Spotify
   sign-in return page (`spotify.html`) and the demo copy of the phone app (`index.html`, `play.html`). So before
   the flip, the site has to be cut down to a folder holding only the pages that must be public, and Andrew has to
   point Pages at that folder (GitHub -> the repository -> Settings -> Pages; the API for it is not open to Claude).
   **Decided, Andrew 10:11 am Dec 12: KEEP the public demo of the phone app** (he was told its page code stays
   readable). So the site folder holds `spotify.html`, `index.html`, `play.html`, the manifests and icons.
   This repository (barkaoke) has no website: nothing to do here.
3. **ParlayLabs (`callis11/parlay-lab`) needs three things before it can go private** (read from a copy of the
   repository on Dec 12; that repository belongs to another Project, and this chat is not allowed to write to it,
   so its own chat has to do the work):
   - **Its timer breaks the minute the repository is private.** `cloudflare/worker.js` reads `schedule.json` from
     `raw.githubusercontent.com/callis11/parlay-lab/main/schedule.json` with no login. Private = "schedule.json 404"
     = none of the timer's jobs start: no live prices, almost no refreshes. Fix: read it from the website instead
     (`https://parlaylabs.net/schedule.json`, which stays open) or with the worker's `GH_TOKEN` (then that token
     also needs "Contents: read"). The worker's code is pasted into Cloudflare by hand, so Andrew (or a Cloudflare
     connection) has to put the new version there.
   - **Its automatic jobs stop being free.** About 980 runs a week in December 2026: 925 started by the timer from
     `schedule.json` (610 of them the 5-minute live prices, 219 refreshes) and 57 by GitHub's own schedule. Every
     run is billed as at least one minute, so about 4,200 minutes a month, more if runs take over a minute.
     GitHub's billing pages (read Dec 12): free on a public repository; on a private one they come out of the
     plan's allowance, which on Pro covers 3,000 minutes of the standard Linux runner ($0.006 a minute). Past that
     they are billed, and with the default budget of $0 the jobs simply stop for the rest of the month. Two ways
     out: run the short jobs on the 1-core runner (`runs-on: ubuntu-slim`, $0.002 a minute, jobs up to 15
     minutes), which brings 4,200 runs to roughly a third of the cost; or set a small budget (about 1,200 extra
     minutes at $0.006 is about $7 a month). The long backtests (up to 300 minutes each) would eat the allowance
     on their own: count them.
   - **Its website is the top folder, so everything in it is downloadable** (the job scripts, `backtest/`,
     `cloudflare/`, the handoff and session notes), private or not. The site has to be published from a folder
     that holds only what a visitor's browser needs, and Andrew has to point Pages at it. What the page itself
     runs in the browser (`index.html`, its JavaScript, the data files) stays readable by anyone who opens the
     site: that is what "sites open" means, no setting changes it.
   - Not affected: the ticker reads ParlayLabs from `callis11.github.io/parlay-lab` (the website), and the
     `ODDS_API_KEY` secret stays where it is.
4. **The key.** One fine-grained personal access token: resource owner callis11, "Only select repositories"
   (barkaoke, bar-ticker), permission Contents: Read-only, nothing else. Since October 2024 a fine-grained token on
   a personal account may be created with no expiration; pick that, or the devices go quiet the day it runs out.
   Andrew creates it and types or pastes it himself. It is shown once.
5. **Claude keeps working.** No new connector: private repositories go through the same GitHub connection. The
   Claude GitHub app on his account has to be allowed to see them (it sees all three repositories today). There
   are reports of private repositories on personal accounts not showing up in Claude, so flip one and check.
6. **Pages on a private repository needs GitHub Pro** (he has it now), and the site stays public either way.

## The plan

**Step 0. First see that the move worked.** Top of `HANDOFF.md`. Andrew saw version 101 on the PC at 10:11 am
Dec 12 (the hand-over ran). Version 102 exists only here: don't build on the new `sync.ps1` before the PC shows 102.

**Step 1. Every download can carry the key, and still works without one.** While the repositories are public
nothing changes; that is what makes this safe to roll out first.
- A key file on each device, readable by the system only: `C:\ProgramData\karaoke\github-key.txt`,
  `C:\ProgramData\karaoke-helper\github-key.txt`, `/home/pi/.bar-ticker-key`.
- Windows scripts: one function used by `sync.ps1`, `apply.ps1` (`Get-File`) and `update-now.ps1`. With a key:
  `https://api.github.com/repos/callis11/<repo>/contents/<path>?ref=main`, headers `Authorization: Bearer <key>`
  and `Accept: application/vnd.github.raw+json`, written straight to a file with `-OutFile` (so PowerShell never
  tries to read the answer as JSON). If that fails, or there is no key: the raw address, as today. **Send the key
  to `api.github.com` only**, never with the downloads of yt-dlp, deno, Python or PyTorch.
- `fastvoice.py` (`new_home()` and the version check) and `helper-run.ps1`: the same two-way fetch.
- The Pi: `pi/update.sh` passes the key to `git pull` (an `http.extraheader` for github.com) when the file is
  there; `ticker.py` reads `alerts.ticker` the same two ways. **`update.sh` is the one thing that reaches the Pi:
  a mistake in it strands the ticker until someone plugs in a keyboard. Keep the change to a few lines, test it
  with a real private repository before it goes to main, and do it while Andrew is home.**
- One place to enter the key: the phone app's Setup page on the ticker (he pastes it once). The ticker keeps it,
  hands it to the karaoke PC (the word finder, which runs as the system), and the PC hands it to the helper when
  it calls in. All on the home network. Until then each device shows "no key yet".
- Each device says whether its key works: with the key, ask `api.github.com/repos/callis11/barkaoke` and show the
  answer ("key works" / "GitHub refused it") in the app. While a repository is public this only proves the key is
  real, not that it covers that repository: step 3 proves that.

**Step 2. Cut bar-ticker's website down** to a folder with only the public pages; Andrew points Pages at it.
`ticker.py` (`SPOTIFY_RETURN`) and `index.html` name the address; keep it the same.

**Step 3. The flip, one repository at a time, Andrew present.** barkaoke first (no website, only the two PCs read
it): he makes it private; within 15 minutes the PC's `update.log` shows a clean check, or raise the version by one
to see a whole update come through the key; the helper's log shows it fetched its program. If anything is refused,
he makes it public again (one tap, nothing lost), fix, retry. Then bar-ticker the same way, watching the Pi take a
commit. ParlayLabs last, by its own chat, once the three things in point 3 are done.

## Not decided / open
- ParlayLabs' jobs: the 1-core runner, a small budget, or fewer runs (point 3). Its chat and Andrew decide.
- After the flip the old address safety net in `sync.ps1` (part 2) can only work with the key too: give it the
  same two-way fetch in step 1.
