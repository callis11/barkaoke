#!/bin/bash
# A travelling player ("Karaoke Go") with no link home, using the files in /tmp/rig/$1 as its phone app folder.
dir=$1; cd /tmp/rig
pkill -f "barkaoke.py"; pkill -f "ticker.py --standin"; pkill -f "app.py --port"; pkill -f tvpage.py; sleep 2
rm -rf go/player go/songs; mkdir -p go/songs; cp -r ${2:-/home/claude/barkaoke/karaoke-pc} go/player
cat > go/player/barkaoke.json <<EOT
{"port": 5555, "songs": "/tmp/rig/go/songs", "ytdlp": "/tmp/rig/bin/yt-dlp", "open_tv": false, "wf": "http://127.0.0.1:5756",
 "front_port": 8190, "standin_port": 8101, "standin_dir": "/tmp/rig/$dir", "home": "http://127.0.0.1:5999", "name": "karaoke-go", "open_mic": false}
EOT
date +%s.%N > go-start.txt
(cd go/player && setsid nohup python3 barkaoke.py > ../player.log 2>&1 < /dev/null &)
