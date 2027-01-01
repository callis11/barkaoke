#!/bin/bash
# An update swaps the app right after the player restarts (the app is stopped once, early). That one early stop must
# not count toward "failed twice" much later. Both programs are on the disk here, as on Andrew's PCs.
cd /tmp/rig
pkill -f "barkaoke.py"; pkill -f "ticker.py --standin"; pkill -f "app.py --port"; pkill -f tvpage.py; pkill -f wf_stub.py; sleep 2
rm -rf app-both pc/songs pc/player; mkdir -p pc/songs; cp -r standin-old app-both; cp /home/claude/barkaoke/karaoke-pc/app/* app-both/; cp -r /home/claude/barkaoke/karaoke-pc pc/player
cat > pc/player/barkaoke.json <<EOT
{"port": 5555, "songs": "/tmp/rig/pc/songs", "ytdlp": "/tmp/rig/bin/yt-dlp", "open_tv": false, "wf": "http://127.0.0.1:5556",
 "front_port": 8190, "standin_port": 8101, "standin_dir": "/tmp/rig/app-both", "ticker_hosts": ["127.0.0.9"], "open_mic": false}
EOT
(cd pc/player && setsid nohup python3 barkaoke.py > ../player-reset.log 2>&1 < /dev/null &)
up() { for i in $(seq 1 60); do sleep 1; curl -s -m 2 -o /dev/null http://127.0.0.1:8101/api/admin && return 0; done; return 1; }
stop_app() { fuser -k 8101/tcp > /dev/null 2>&1; }
up && echo "1. the app is up" && stop_app && echo "   stopped early (as an update does)"
up && echo "2. it came back by itself"; sleep 80
stop_app; echo "3. stopped after 80 s of running"; up && echo "   back"; stop_app; echo "4. stopped early again"
up && echo "5. back again"
sleep 2
grep -E "phone app" pc/player-reset.log | cut -c1-160
ps aux | grep -c "[a]pp.py --port 8101 --place home"
