#!/usr/bin/env python3
"""A stand-in for yt-dlp in the travel tests (YouTube can't be reached from the test workspace).

  search:    ... -j --flat-playlist ytsearch10:<query>   -> prints the lines of <rig>/search.json[<query>]
  download:  ... -o <out template> https://www.youtube.com/watch?v=<id>
             -> copies <rig>/catalog.json[<id>] to the output name, printing progress lines over a few seconds.
                An id listed in <rig>/fail.json exits 1, like a video YouTube refuses.
The rig folder is the folder above this script's folder (the tests copy it to <rig>/bin/yt-dlp)."""
import json, os, shutil, sys, time

RIG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name, default):
    try:
        with open(os.path.join(RIG, name)) as f:
            return json.load(f)
    except Exception:
        return default


a = sys.argv[1:]
with open(os.path.join(RIG, "ytdlp.log"), "a") as f:
    f.write(" ".join(a)[-160:] + "\n")
s = next((x for x in a if x.startswith("ytsearch")), None)
if s:
    q = s.split(":", 1)[1].lower()
    for row in load("search.json", {}).get(q, []):
        print(json.dumps(row))
    sys.exit(0)
url = a[-1]
yt = url.split("v=")[-1]
if yt in load("fail.json", []):
    print("ERROR: [youtube] %s: Video unavailable" % yt)
    sys.exit(1)
src = load("catalog.json", {}).get(yt)
out = a[a.index("-o") + 1].replace("%(ext)s", "mp4")
if not src:
    print("ERROR: unknown id in the test catalog")
    sys.exit(1)
for pct in (5, 20, 35, 50, 65, 80, 95, 100):
    print("[download]  %.1f%% of 4.50MiB at 1.00MiB/s ETA 00:0%d" % (pct, max(0, (100 - pct) // 20)), flush=True)
    time.sleep(float(load("slow.json", 0.4)))
shutil.copy(src, out)
