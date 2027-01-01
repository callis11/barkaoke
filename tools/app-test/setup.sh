#!/bin/bash
# Lays the tests out where their scripts expect them. They use fixed places: /tmp/rig, /tmp/cut, /tmp/wf, /tmp/r5, and
# this repository at /home/claude/barkaoke.      bash tools/app-test/setup.sh [/path/to/a/bar-ticker/checkout]
# (The bar-ticker checkout is only for the "old app" side of the evening comparison, run_side.sh old.)
set -e
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(dirname "$(dirname "$HERE")")
[ "$REPO" = /home/claude/barkaoke ] || echo "NOTE: the scripts expect the repository at /home/claude/barkaoke (this one is at $REPO)"
mkdir -p /tmp/rig/bin /tmp/rig/media /tmp/rig/none /tmp/cut /tmp/wf /tmp/r5
cp "$HERE"/rig/*.sh "$HERE"/rig/*.json /tmp/rig/
cp "$REPO/tools/travel-test/fake_ytdlp.py" /tmp/rig/bin/yt-dlp; cp "$REPO/tools/travel-test/fake_wordfinder.py" /tmp/rig/
chmod +x /tmp/rig/bin/yt-dlp /tmp/rig/*.sh
cp "$HERE"/{lint.js,es2019.js,scenario.py,cmp_evening.py,truth.py,cmp_truth.py,go_truth.py,tvpage.py,pair_test.py,home_test.py} /tmp/cut/
cp "$HERE"/{wf_stub.py,test_reports.py} /tmp/wf/
cp "$HERE"/{snap.py,cmp_snap.py,replay.py,gone_check.py,guest_add.py,guest_ideas.py,up.sh} /tmp/r5/; chmod +x /tmp/r5/up.sh
for n in a b c d; do                                   # four 90-second "songs" (a test picture and a tone)
  [ -f /tmp/rig/media/$n.mp4 ] || ffmpeg -v error -f lavfi -i testsrc=size=320x180:rate=15 -f lavfi -i sine=frequency=440 -t 90 -c:v libx264 -pix_fmt yuv420p -c:a aac /tmp/rig/media/$n.mp4
done
(cd /tmp/cut && { [ -d node_modules/eslint ] || npm install --silent acorn acorn-walk eslint@8 eslint-scope@7 postcss postcss-selector-parser; })
if [ -n "$1" ]; then rm -rf /tmp/rig/standin-old; cp -r "$1" /tmp/rig/standin-old; rm -rf /tmp/rig/standin-old/.git; fi
python3 -c "import playwright" 2>/dev/null || echo "NOTE: the browser tests need Playwright and Chrome (pip install playwright; playwright install chrome)"
echo "ready: see tools/app-test/README.md for what to run"
