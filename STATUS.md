# STATUS — what's true right now (keep this short; history lives in HANDOFF.md)

_Last updated: Jan 1, 2027, 3:30 pm by Claude. Update this page whenever something here changes._

## The two karaoke PCs (same program, `pc-version.txt`; Karaoke Go = `travel.json` with "home")
| | Bar PC (basement) | Karaoke Go (travel) |
|---|---|---|
| Hardware | wo-we P7, Ryzen, 16 GB | Z83-V, Atom x5, 4 GB — weak, keep it light |
| Address at home | 192.168.4.100 (:5555 player, :80 front door) | 192.168.4.90 (:5555 player, :8080 phone app) |
| Songs | C:\Users\karaoke\karaoke-songs (~4,500) | D:\karaoke-songs (250 GB card), copies from home over Tailscale |
| Word timing | does it all | none (asks home) |
| Phone app | the ticker's app (Pi, 192.168.5.0) while the ticker is on; the PC's own app (`karaoke-pc/app`) while it's off | always its own app (`karaoke-pc/app`), admin PIN; never looks for a ticker |
| Game in the corner | works, mute works (v140) | works on 155: muted, found by profile (v153) |

## Rules that bite
- Push code, then bump `pc-version.txt`. Both PCs take files from the exact commit (since 129), so it's safe together.
- Check `http://<pc>:5555/api/info` → `version` + `code` (sha1 of barkaoke.py) to know what's really running.
- Karaoke Go: no PowerShell process lookups in loops (they never answer on the Atom): use psutil (`procs_psutil`, `kill_profile`, `browser_profile`).
- Karaoke Go's mouse / window / sound controls answer only through its PIN app (v156). Reading `/api/info`, `/api/corner` is open.
- Mouse pointer: Windows hides it when no real mouse is plugged in. Both PCs have a USB mouse attached for this (Andrew's choice); Mouse Keys stays off.
- **The PCs' phone app is this repository's own since v186: `karaoke-pc/app/`** (app.py + pages; standard Python only). Nothing of it comes from bar-ticker. A change to the PCs' pages is made here; a change to the ticker's own app (bar-ticker) no longer reaches the PCs. No 6-minute wait: the PCs take the app from the same commit as the player.
- App pages must parse as ES2019 (old iPad mini 2): no `??`, `?.`; iPad copies via `tools/ipad/build.py` here (the ticker's own: `bar-ticker/tools/ipad/build.py`).
- Before pushing an app change: `tools/app-test/README.md` (the real player, app and pages on Linux, in Chrome).
- Fire TV: 192.168.4.33 (reserved in eero), ADB allowed. TV is sent "home" only when leaving Karaoke on the TV.
- Andrew wants: plain English, push without asking (just tell), HANDOFF updated every change.

## Open right now
- Karaoke Go: set Windows to the TV's recommended resolution (1680x1050 is cropped); QR code was blank (v155 draws canvases without the GPU) — confirm.
- Karaoke Go crashes ("page having a problem", STATUS_ACCESS_VIOLATION): v152 restarts the screens by itself and logs memory; watch `/api/info` → `tv_fixes`, `mem`.
- Waiting on Andrew's OK: Windows speed settings on Karaoke Go (power plan, Search indexing, SysMain, visual effects, background apps).
- Planned, not built: no automatic updates on Karaoke Go away from home Wi-Fi; backup song source when home can't be reached; mic box decision (see HANDOFF).
- Bar audio: a mixer is planned (PC 3.5 mm + TV 3.5 mm + mic). Until the PC's jack is cabled, "Karaoke on the ticker" has no PC sound.
- Open mic picks one upload per song: the owner's pick, else the artist's own channel/label/VEVO; never a cover or concert take (v160).
- One copy of each song per kind (one karaoke track, one sing-along): extras move to the songs folder's "retired" folder every 10 min, best copy kept (v162).
- The "retired" folder empties itself: each copy is deleted 30 days after it was retired (v163, Andrew OK'd).
- Karaoke Go keeps a stock of ~150 open-mic songs copied from the bar PC, so open mic works there too (v165).
- Trivia on the TV can play open-mic music videos quietly behind the questions (Trivia card switch, v167).
- A guest's song never starts before its words are ready (15-minute safety net only; v168).
- Karaoke Go (new 8 GB PC, Intel HD 530): the game window opens like the bar PC's, and Netflix with graphics acceleration off. Netflix works there now (Andrew confirmed Dec 25, on v174); which of the two changes cured it isn't known. Netflix in the game window also loads on the bar PC.
- Who's next survives an update or restart (player\line.json, kept 45 min; v174, file moved in v175). Automatic updates still wait while a guest's song is playing or waiting.
- Words: a live / acoustic take or a two-artist credit that finds no lyrics under its YouTube name is looked up again without those extras (v174).
- A song no longer starts over when it reaches its end (the TV page could lose its "ended" on a busy PC; fixed + safety net, v175).
- **One address for the app at home (v176):** phone http://192.168.4.100/ , iPad http://192.168.4.100/ipad . It is the ticker's app while the ticker is on and the karaoke PC's copy while it is off, and an open page moves over by itself (about a minute after the ticker goes off, about 30 s after it comes on). Needs the karaoke PC on. The ticker's own address (192.168.5.0) still works, only while the ticker is on. Guests' code on the TV is unchanged.
- **Ticker off at home:** the PC's copy of the app has Karaoke on the TV, Jukebox on the PC and No music (v176). No Spotify connection there (music is picked from Spotify on a phone or the PC remote; guests' jukebox requests need the ticker) and no TV input switch (TV remote).
- The TV's QR code follows the network: asked every 10 s, so a PC that starts with no Wi-Fi or changes Wi-Fi shows the right code within seconds (v177). Not yet seen on Karaoke Go itself.
- **TO CONFIRM (Dec 31): Karaoke Go's game window was "super small" and wouldn't go to the middle.** Likely cause: the PC signed in with the TV off, so Windows gave the player sizes divided by 3 once the 4K TV came on (300% scale), and the cut that trims the window to its picture was 3x too small. v179 makes the player use the screen's real pixels on every thread. Works on the bar PC (real Windows, checked 1:54 am). Karaoke Go, 9:14 am Dec 31: picture the right size (1612x906 on 3840x2160), but the PC had been restarted with the TV on, so the bad case (start with the TV off) has not been seen since the fix. Check: bar PC `/api/info` -> `traveller_last.diag.corner` (`screen` should read 3840x2160, `history` shows each try; readable with no approval, even after Karaoke Go is off). Fallback: restart Karaoke Go with the TV already on.
- The game window reads the TV's size only when the game is turned on (the On button, anything that turns it on from off, or the player starting with it on) and keeps it through a change of service or link (v181-182, Andrew's rule). If the TV's size differs later, the game card in the app says to turn it off and on. A PC that starts with the game on and the TV off will show a small game until that off-and-on.
- 🔄 Update button on the PC's own admin page (Karaoke Go: 🔒 Admin, beside the health line), v183: installs the newest version now, or says it's already on it. Not yet tried on a real PC.
- **No mouse plugged in (Karaoke Go):** Windows draws no pointer then. From v184 the player draws its own arrow on the TV while the phone pad is used and for 25 s after the game is made big. On Karaoke Go always; at home only when Windows shows none.
- The bar PC's copy of the app keeps its music choice (No music / Jukebox on the PC) until the ticker is back, however long that is (v180; before, a choice older than a day was dropped at the next restart, and the open mic played in the empty basement from 1:45 to 8:44 am on Dec 31). Bar PC set back to No music at 8:44 am with Andrew's yes.
- **The app fell back to the old PiKaraoke view on a busy PC** (white "Find & add songs" box, no Add a song, no ⬆ 🔁 ✕, "(getting it 78%)"; Andrew, New Year's Eve on Karaoke Go): the app took a slow `/api/info` for "a plain PiKaraoke". Fixed in bar-ticker, reaches the PCs with v185: the player's own `/now_playing` answer says which player it is. NOT confirmed on a real PC. Next: make `/api/info` light (the place name and the PIN still wait on it).
- **v186 (Jan 1, 2027): each PC runs its own app; NOT yet seen on a real PC.** After it installs, check `http://<pc>:5555/api/standin?test=1`: `"program": "app.py"` and `"ok": true`; the player's log says "started the phone app: app.py ...". If it says "the phone app failed twice", the PC went back to the ticker's old copy by itself (still works): read `C:\ProgramData\karaoke\standin\standin.log` for why. Karaoke Go's app should now open within seconds of the player starting (it used to take 30-45 s).
- **v187 (Jan 1, 2027, afternoon): unused code removed, nothing the PCs do changed; NOT yet seen on a real PC.** The guests' page lost the Spotify jukebox's half (votes, its idea tabs; a PC never showed them), the app's answers lost three fields no page reads, three unreferenced names left the player and word finder. `/api/info` should say `version` 187, `code` 10faf092c9. Still kept until 186+ is seen working on both PCs: the fall-back to the old copy of the app on the PC's disk.
- **The ticker (bar-ticker `ef694b3`, Jan 1): its stand-in mode and plain-PiKaraoke support are gone** (the PCs have had their own app since 186), and with "Words" picked a song with no words now shows NOW SINGING and the song on the sign instead of nothing. Sandbox only (the sign read off the pretend LEDs, 14 of 14); NOT seen on the Pi. If the sign is dark after it updates: `sudo journalctl -u ticker -n 50` on the Pi; last good commit `55b484f`.
- **👎 Words were off is a list (v186):** the word finder at home keeps it (`reports.json`), redoes the song (a sing-along's voice timing on the arcade PC when its helper is on), then the row waits in the app under the playing song for 👍 Fixed / 👎 Still off / ✕. Works from Karaoke Go (kept there and sent when home answers) and on the ticker's app. Tested in the sandbox only; to confirm with the real arcade PC: does a row come back "Redone by the arcade PC (DESKTOP-...)".
