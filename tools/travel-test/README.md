# Travel tests (a home player and a travelling player talking to each other)

What was run for PC version 106 (Dec 13, 2026). YouTube can't be reached from the test workspace, so three
stand-ins take its place and the place of the link:

- `fake_ytdlp.py`: copied to `<rig>/bin/yt-dlp`. Answers searches from `<rig>/search.json` and "downloads" by
  copying a file named in `<rig>/catalog.json`, slowly enough to see progress. Ids in `<rig>/fail.json` fail.
- `fake_wordfinder.py <rig> <port>`: the home PC's word finder. `/status` is `<rig>/wf.json`, so a test can say a
  song's words are "working".
- `flaky.py <port> <home port> <rig>`: sits between the two players and cuts a song copy after 1 MB as many times
  as `<rig>/cuts-left.json` says.

The rig: two folders, each with `player/barkaoke.py`, `player/tv.html` and `player/barkaoke.json`.

    home:       {"port": 5655, "songs": "<rig>/home/songs", "ytdlp": "<rig>/bin/yt-dlp", "open_tv": false,
                 "wf": "http://127.0.0.1:5656", "front_port": 8290, "standin_port": 8291}
    traveller:  the same with its own ports and songs folder, plus
                 "home": "http://127.0.0.1:5660" (the flaky link), "wf": "http://127.0.0.1:5756", "name": "karaoke-go"

Start the pretend word finder, home, the link, then the traveller, each by its full path (a restart that leaves
the old one running fails quietly on "address already in use": that happened once here). Then pick songs on the
traveller with `POST /api/add` and watch `GET /api/state`. TRAVEL.md lists every case that was run.

Two things were checked by loading the real program as a module instead: the real word finder's `watcher()`
against the home player (does it put a traveller's song first), and `travel_trim()` with a made-up free-space
reading.
