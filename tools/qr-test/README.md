# QR code test (the TV's "scan to pick your song" code when the network comes and goes)

`run.py` starts the real player with its address read from a file instead of from the network.
`test.py` opens the real `tv.html` in Chrome and reads the codes off the page like a phone would.

What was run for PC version 177 (Dec 30):

1. A copy of `karaoke-pc/` with this `barkaoke.json` beside `barkaoke.py`:
   `{"port": 5655, "open_tv": false, "front_port": 8090, "standin_port": 8091, "standin_dir": "<a folder that isn't there>",
   "songs": "<an empty folder>", "ticker_hosts": ["127.0.0.9"], "open_mic": false}`
2. `python test.py <that copy> 5655`. It checks: no network at start (the built-in code), the network arrives
   (hotspot address), the address changes (house Wi-Fi), the network is lost (the last code stays), back on a
   third network, the open mic's small copy and a trivia join picture follow, no redraw while nothing changes,
   no page errors.
3. The same against version 176's files: steps 2 to 8 fail (the TV keeps the built-in code).

The open mic is faked in the browser (the answer to `/api/player` is changed on its way to the page), and the
trivia picture is an `<img id="tqr">` added by the test. Nothing here runs on Windows.
