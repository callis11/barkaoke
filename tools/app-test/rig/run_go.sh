#!/bin/bash
# A travelling player ("Karaoke Go") with no link home: how soon after the player starts does its phone app answer?
#   run_go.sh [DIR] [PLAYER]    DIR: a folder in /tmp/rig to use as its phone app folder (default: a fresh copy of the
#                               repository's karaoke-pc/app, PIN 4321); PLAYER: the karaoke-pc folder to run
dir=${1:-app-go}; cd /tmp/rig
pkill -f "barkaoke.py"; pkill -f "ticker.py --standin"; pkill -f "app.py --port"; pkill -f tvpage.py; sleep 2
if [ -z "$1" ]; then
  rm -rf app-go; cp -r /home/claude/barkaoke/karaoke-pc/app app-go; rm -rf app-go/__pycache__
  python3 -c "
import hashlib, json
json.dump({'salt': 'ab', 'hash': hashlib.sha256(b'ab4321').hexdigest(), 'secret': 'c' * 32}, open('/tmp/rig/app-go/admin.json', 'w'))"
fi
rm -rf go/player go/songs; mkdir -p go/songs; cp -r ${2:-/home/claude/barkaoke/karaoke-pc} go/player
cat > go/player/barkaoke.json <<EOT
{"port": 5555, "songs": "/tmp/rig/go/songs", "ytdlp": "/tmp/rig/bin/yt-dlp", "open_tv": false, "wf": "http://127.0.0.1:5756",
 "front_port": 8190, "standin_port": 8101, "standin_dir": "/tmp/rig/$dir", "home": "http://127.0.0.1:5999", "name": "karaoke-go", "open_mic": false}
EOT
date +%s.%N > go-start.txt
(cd go/player && setsid nohup python3 barkaoke.py > ../player.log 2>&1 < /dev/null &)
for i in $(seq 1 150); do
  if curl -s -m 1 -o /dev/null http://127.0.0.1:8101/api/admin; then
    python3 -c "import time; print('the phone app answered %.1f s after the player was started' % (time.time() - float(open('/tmp/rig/go-start.txt').read())))"; break
  fi
  sleep 0.2
done
grep -E "phone app" go/player.log | cut -c1-160
curl -s -m 5 http://127.0.0.1:8101/api/admin; echo
