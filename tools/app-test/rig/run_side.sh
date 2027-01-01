#!/bin/bash
# One clean run of the evening against the old copy of the app (the ticker's program) or the new one.   run_side.sh old|new
side=$1; cd /tmp/rig
pkill -f "barkaoke.py" ; pkill -f "ticker.py --standin"; pkill -f "app.py --port"; pkill -f tvpage.py; sleep 2
rm -rf pc/songs pc/player; mkdir -p pc/songs; cp -r /home/claude/barkaoke/karaoke-pc pc/player; rm -f ytdlp.log
if [ "$side" = new ]; then                               # the app as it is in the repository now (with a PIN of 4321 saved, as the other rigs have)
  rm -rf app-new; cp -r /home/claude/barkaoke/karaoke-pc/app app-new; rm -rf app-new/__pycache__
  python3 -c "
import hashlib, json
json.dump({'salt': 'ab', 'hash': hashlib.sha256(b'ab4321').hexdigest(), 'secret': 'c' * 32}, open('/tmp/rig/app-new/admin.json', 'w'))"
fi
for d in standin-old app-new; do rm -f $d/plays.json $d/standin-mode.json $d/pikaraoke.json $d/trivia_web.json $d/spotify.json; done
dir=$([ "$side" = old ] && echo /tmp/rig/standin-old || echo /tmp/rig/app-new)      # new: the player starts its own app, as on the PC
cat > pc/player/barkaoke.json <<EOT
{"port": 5555, "songs": "/tmp/rig/pc/songs", "ytdlp": "/tmp/rig/bin/yt-dlp", "open_tv": false, "wf": "http://127.0.0.1:5556",
 "front_port": 8190, "standin_port": 8101, "standin_dir": "$dir", "ticker_hosts": ["127.0.0.9"], "open_mic": false}
EOT
(cd pc/player && setsid nohup python3 barkaoke.py > ../player-$side.log 2>&1 < /dev/null &)
for i in $(seq 1 40); do sleep 2; curl -s -m 2 http://127.0.0.1:5555/api/standin | grep -q '"ticker_up": false' && break; done
for i in $(seq 1 20); do sleep 1; curl -s -m 2 -o /dev/null http://127.0.0.1:8101/api/karaoke && break; done
(cd /tmp/cut && setsid nohup python3 tvpage.py http://127.0.0.1:5555/tv 12 > tv.log 2>&1 < /dev/null &); sleep 6
python3 /tmp/cut/scenario.py http://127.0.0.1:8101 /tmp/rig/evening-$side.json
