#!/bin/bash
# up.sh NAME PORT PLACE : (re)start a copy of the app dir /tmp/r5/NAME on PORT; its pid goes in NAME-PORT.pid
name=$1; port=$2; place=$3
[ -f /tmp/r5/$name-$port.pid ] && kill $(cat /tmp/r5/$name-$port.pid) 2>/dev/null; sleep 0.5
python3 -c "
import hashlib, json
json.dump({'salt': 'ab', 'hash': hashlib.sha256(b'ab4321').hexdigest(), 'secret': 'c' * 32}, open('/tmp/r5/$name/admin.json', 'w'))"
cd /tmp/r5/$name && setsid nohup python3 app.py --port $port --place $place > /tmp/r5/$name-$port.log 2>&1 < /dev/null &
echo $! > /tmp/r5/$name-$port.pid
