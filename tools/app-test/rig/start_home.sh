#!/bin/bash
cd /tmp/wf && setsid nohup python3 wf_stub.py 5656 /tmp/rig/home/songs /tmp/rig/wfcache /tmp/rig/reports-home.json > /tmp/rig/wf-stub.log 2>&1 < /dev/null &
echo $! > /tmp/rig/home-wf.pid
cd /tmp/rig/home/player && setsid nohup python3 barkaoke.py >> ../player.log 2>&1 < /dev/null &
echo $! > /tmp/rig/home-player.pid
