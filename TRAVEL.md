# The travelling player

A second, small PC that goes to a friend's house while the karaoke PC stays home. It plays what the PC at home
has prepared, on the same TV screen, with the same phone pages. It never analyzes a song.

Andrew, Dec 12-13, 2026: a player "that travels and plays the songs the karaoke PC has prepared", that "pulls songs
from karaoke pc". He first named the spare 1 GB Pi 4 for it; when told that Pi would likely need its own TV screen
written (see the last point under "What it can't do yet"), he asked about the old mini PC. **The old mini PC (Z83-V: Atom
x5-Z8350, 4 GB, Windows 10 Pro) is the travelling player**: it shows the web TV screen as it is and already ran
this whole system until Dec 10. The Pi is kept as a spare.

## How it works

- The traveller has a file `C:\ProgramData\karaoke\travel.json` that names the PC at home:
  `{"home": "http://100.x.y.z:5555", "name": "karaoke-go"}`. That file is what makes a player a travelling player.
- The two PCs reach each other over **Tailscale**, a private link between Andrew's own devices (free personal
  plan). Nothing is opened on the router. At home the same link is used, so there is one setup, not two.
- Every few seconds the traveller tells home what is in ITS line (`POST /api/remote/line`). Home fetches what it
  doesn't have, like a guest's own pick, and its word finder treats those songs as urgent, exactly like songs in
  its own line (so the gaming PC helps when it is on). The songs never go into home's own line or onto its TV.
- When home has the video, the traveller copies it (`/media/...`, picked up where it stopped if the link drops),
  keeps the copy, and plays it. A song sung once is on the traveller from then on.
- Words: the TV screen and the phone pages ask the word finder's port (5556). On a traveller the real word finder
  stays asleep and the player answers on that port itself: it asks home (`/api/remote/words`), and keeps every
  answer beside the songs (`<songs>\words`), so a song sung before has its words with no link home.
- Searching is home's search: home's whole library first, then YouTube from home.
- A travelling player always serves its own phone app, also at home, and from the first second after it starts
  (`karaoke-pc/app`: this project's own since PC version 186, nothing of it comes from the ticker's project). It
  never looks for a ticker: the ticker at home belongs to the PC at home.
- 👎 Words were off works from a traveller (PC version 186). The song goes on home's list (`/api/remote/redo`), home
  redoes its words (a sing-along's voice timing on the arcade PC when its helper is on), and the row then waits in
  the app, on either PC, for 👍 Fixed or 👎 Still off (`/api/remote/reports`). With no link home the report is kept
  beside the songs (`<songs>\words\reports-to-send.json`) and goes home by itself when home answers. The playing
  song's report card (Words / On time) shows too.
- Trivia works too (PC version 107): the host starts a game from the Trivia card in the app, guests tap 🧠 Trivia
  on the page they picked songs on, and the questions and scores show on the TV between songs. "Name that tune"
  is left out: it plays through Spotify on the ticker.
- When the drive runs low (under 3 GB free, `"keep_gb"` in travel.json), the copies sung longest ago are dropped,
  never one playing or in line. Home keeps every original.

With no link home: songs already on the traveller play, with their saved words. A karaoke version it doesn't have
is fetched straight from YouTube (those carry their own words). A sing-along it doesn't have is refused with
"Can't reach home for this one right now. Try its karaoke version."

## Setting it up (Andrew, once; about 20 minutes)

1. **Tailscale on the karaoke PC at home.** Install from tailscale.com/download, sign in (Google, Apple or
   GitHub). Then in PowerShell as administrator:

       Set-ExecutionPolicy -Scope Process Bypass -Force; irm https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc/setup-link.ps1 | iex

   It names this PC `karaoke-home` on Tailscale, keeps Tailscale running with nobody signed in to Windows, and
   makes one firewall rule ("Karaoke travel link": port 5555, from Tailscale addresses only).
2. **The old mini PC.** Plug it into a TV or monitor with a keyboard, and switch it on. It is still called
   `karaoke`, the same as the PC at home, so rename it first: Settings, System, About, "Rename this PC",
   `karaoke-go`, restart. It then updates itself within about 15 minutes (it still looks at the old bar-ticker
   address, and the hand-over sends it here). Because it has 4 GB of memory, the update leaves the voice-timing
   tools off it.
3. **Tailscale on the old mini PC.** Install it, sign in to the SAME account. Then in PowerShell as administrator:

       Set-ExecutionPolicy -Scope Process Bypass -Force; irm https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc/setup-travel.ps1 | iex

   It finds `karaoke-home`, writes travel.json and starts the update check (and renames the PC if step 2 was
   skipped). Restart the PC when it says so.
4. **In Tailscale's admin page** (login.tailscale.com/admin/machines): for `karaoke-home` and `karaoke-go`, the
   three dots, "Disable key expiry". Otherwise the link stops after about six months.
5. **Check it:** on the old PC's TV, scan the code, search a song, pick it. It should arrive and play with words.
   `http://karaoke-go:5555/api/info` shows `"travel": {"ok": true, ...}`; the home PC's shows `"traveller":
   "karaoke-go"` while the traveller is on.

At a friend's house: plug into the TV, join their Wi-Fi on the PC (keyboard needed the first time at each house),
wait a minute, scan the code on the TV.

## What it can't do yet

- Switching a song between its karaoke version and its music video works, but the other version is only copied
  when someone asks for the switch, so the first switch of a song waits for a copy.
- The old mini PC is Windows 10, which no longer gets security updates. Use it on Wi-Fi you trust.
- Its built-in drive is small. `"songs": "D:\\karaoke"` in travel.json puts the copies on a USB drive.
- A Raspberry Pi as the traveller is not built. The TV screen is a web page, and the open question is whether a
  1 GB Pi 4 can run a browser playing video with the words drawn over it. What is known (looked up Dec 13): the
  Pi's browser decodes web video on the processor, and in one published test a 4 GB Pi 4 dropped about two thirds
  of the frames on YouTube; the same article says files played from the Pi itself do far better. Nobody has tried
  OUR page on a Pi. The safe design is a video player (mpv) with the words drawn as subtitles, which is a second
  TV screen to write and keep in step. Everything else in this file (the link, the copying, the words) would be
  the same on a Pi, since the player is the same Python program.

## Where the code is

| File | What |
|---|---|
| `karaoke-pc/barkaoke.py`, section "a travelling player" | Home's side (`remote_line`, `remote_files`, `/api/remote/...`) and the traveller's (`travel_loop`, `Downloader.from_home`, `travel_search`, `travel_words`, `travel_status`, `travel_trim`, the small words server) |
| `karaoke-pc/wordfinder.py` | `watcher()` asks the player for a traveller's files; `main()` stays asleep when travel.json is there |
| `karaoke-pc/apply.ps1` | `$travel` / `$small`: no voice-timing tools on a travelling PC or one with under 6 GB of memory |
| `karaoke-pc/setup-link.ps1`, `setup-travel.ps1` | The two one-time setup lines |
| `tools/travel-test/` | The stand-ins the tests used (a pretend YouTube downloader, word finder and bad link) |

## Tested, and not

Tested Dec 13, 2026 in the cloud workspace with two real players talking to each other (one as home, one as the
traveller) and a pretend YouTube: a song home has (copied, byte for byte the same, words served and saved); a
song home doesn't have (home fetches, progress shown, then copied); the link cut twice in the middle of a song
(picked up at the exact byte both times); a song YouTube refuses (the guest is told, home doesn't keep retrying);
home unreachable (saved words, songs on board play, a karaoke version comes straight from YouTube, a sing-along
is refused with the reason); the traveller restarted with no link home; home's words still being worked on (the
traveller waits like home would); home's own line and TV untouched throughout; the real word finder at home
treating the traveller's song as first in line, and dropping it 30 s after the traveller stops calling; the real
word finder staying asleep on a traveller; making room on a full drive; an ordinary home PC behaving as before.

**Not tested: anything on Windows, Tailscale itself, the two setup scripts (proofread and syntax-checked only),
the real TV page on the traveller, and the old mini PC, which has been switched off since Dec 10.** How fast a
song copies depends on the home internet's upload speed, which nobody has measured: at 10 megabits a second a
50 MB song takes about 40 seconds, at 20 about 20.
