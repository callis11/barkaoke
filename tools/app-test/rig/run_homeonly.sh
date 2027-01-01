#!/bin/bash
# The home karaoke PC on its own: the player, its own app (started by the player), and the word finder's list (no video work).
cd /tmp/rig
pkill -f "barkaoke.py"; pkill -f "ticker.py --standin"; pkill -f "app.py --port"; pkill -f tvpage.py; pkill -f wf_stub.py; pkill -f fake_wordfinder.py; sleep 2
rm -rf home app-home wfcache reports-home.json; mkdir -p home/songs
cp -r /home/claude/barkaoke/karaoke-pc home/player; cp -r /home/claude/barkaoke/karaoke-pc/app app-home
python3 -c "
import hashlib, json
json.dump({'salt': 'ab', 'hash': hashlib.sha256(b'ab4321').hexdigest(), 'secret': 'c' * 32}, open('/tmp/rig/app-home/admin.json', 'w'))"
cat > home/player/barkaoke.json <<EOT
{"port": 5555, "songs": "/tmp/rig/home/songs", "ytdlp": "/tmp/rig/bin/yt-dlp", "open_tv": false, "wf": "http://127.0.0.1:5556",
 "front_port": 8190, "standin_port": 8101, "standin_dir": "/tmp/rig/app-home", "ticker_hosts": ["127.0.0.9"], "open_mic": false}
EOT
(cd /tmp/wf && setsid nohup python3 wf_stub.py 5556 /tmp/rig/home/songs /tmp/rig/wfcache /tmp/rig/reports-home.json > /tmp/rig/wf-stub.log 2>&1 < /dev/null &)
(cd /tmp/rig/home/player && setsid nohup python3 barkaoke.py > ../player.log 2>&1 < /dev/null &)
for i in $(seq 1 40); do sleep 2; curl -s -m 2 -o /dev/null http://127.0.0.1:8101/api/karaoke && break; done
(cd /tmp/cut && setsid nohup python3 tvpage.py http://127.0.0.1:5555/tv 10 > tv.log 2>&1 < /dev/null &)
sleep 5
grep "started the phone app" /tmp/rig/home/player.log | tail -1
curl -s -m 5 http://127.0.0.1:8101/api/admin
