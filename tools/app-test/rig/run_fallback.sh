#!/bin/bash
# The safety net: the PC's own app won't start (a broken app.py), the old ticker program is still on the disk -> the
# player goes back to it by itself.
cd /tmp/rig
pkill -f "barkaoke.py"; pkill -f "ticker.py --standin"; pkill -f "app.py --port"; pkill -f tvpage.py; pkill -f wf_stub.py; sleep 2
rm -rf app-bad pc/songs pc/player; mkdir -p pc/songs; cp -r standin-old app-bad; cp -r /home/claude/barkaoke/karaoke-pc pc/player
cp /home/claude/barkaoke/karaoke-pc/app/* app-bad/      # as on a real PC after the update: the NEW pages beside the OLD program
printf 'import sys\nprint("this app is broken on purpose", file=sys.stderr)\nsys.exit(3)\n' > app-bad/app.py
cat > pc/player/barkaoke.json <<EOT
{"port": 5555, "songs": "/tmp/rig/pc/songs", "ytdlp": "/tmp/rig/bin/yt-dlp", "open_tv": false, "wf": "http://127.0.0.1:5556",
 "front_port": 8190, "standin_port": 8101, "standin_dir": "/tmp/rig/app-bad", "ticker_hosts": ["127.0.0.9"], "open_mic": false}
EOT
(cd pc/player && setsid nohup python3 barkaoke.py > ../player-fallback.log 2>&1 < /dev/null &)
for i in $(seq 1 90); do sleep 2; curl -s -m 2 -o /dev/null http://127.0.0.1:8101/api/karaoke && break; done
echo "the app answered after about $((i * 2)) s"
grep -E "phone app|stand-in|standin|own app" pc/player-fallback.log | cut -c1-200
curl -s -m 5 http://127.0.0.1:8101/api/karaoke | cut -c1-80; echo
curl -s -m 30 "http://127.0.0.1:5555/api/standin?test=1" | cut -c1-400; echo
curl -s -m 5 "http://127.0.0.1:5555/api/standin" | cut -c1-300; echo
