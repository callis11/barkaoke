#!/bin/bash
# A home PC (player + the word finder's list, no video work) and a travelling player ("Karaoke Go") that reaches it.
cd /tmp/rig
pkill -f "barkaoke.py"; pkill -f "ticker.py --standin"; pkill -f "app.py --port"; pkill -f tvpage.py; pkill -f wf_stub.py; pkill -f fake_wordfinder.py; sleep 2
rm -rf home go app-go wfcache reports-home.json; mkdir -p home/songs go/songs none
cp -r /home/claude/barkaoke/karaoke-pc home/player; cp -r /home/claude/barkaoke/karaoke-pc go/player; cp -r /home/claude/barkaoke/karaoke-pc/app app-go
python3 -c "
import hashlib, json
json.dump({'salt': 'ab', 'hash': hashlib.sha256(b'ab4321').hexdigest(), 'secret': 'c' * 32}, open('/tmp/rig/app-go/admin.json', 'w'))"
cat > home/player/barkaoke.json <<EOT
{"port": 5655, "songs": "/tmp/rig/home/songs", "ytdlp": "/tmp/rig/bin/yt-dlp", "open_tv": false, "wf": "http://127.0.0.1:5656",
 "front_port": 8290, "standin_port": 8291, "standin_dir": "/tmp/rig/none", "ticker_hosts": ["127.0.0.9"], "open_mic": false}
EOT
cat > go/player/barkaoke.json <<EOT
{"port": 5555, "songs": "/tmp/rig/go/songs", "ytdlp": "/tmp/rig/bin/yt-dlp", "open_tv": false, "wf": "http://127.0.0.1:5556",
 "front_port": 8190, "standin_port": 8101, "standin_dir": "/tmp/rig/app-go", "home": "http://127.0.0.1:5655", "name": "karaoke-go", "open_mic": false}
EOT
/tmp/rig/start_home.sh; sleep 3
cd /tmp/rig/go/player && setsid nohup python3 barkaoke.py > ../player.log 2>&1 < /dev/null &
sleep 4
cd /tmp/cut && setsid nohup python3 tvpage.py http://127.0.0.1:5555/tv 10 > tv.log 2>&1 < /dev/null &
sleep 4
curl -s -m 5 http://127.0.0.1:5555/api/info | python3 -c "import json,sys; j=json.load(sys.stdin); print('Karaoke Go:', j.get('travel'))"
