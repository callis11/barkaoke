"""The real word finder's request handling and its list of reported songs, without the video work: every song file in
a folder is "known", with saved words written here the way the usual work would save them.
   python3 wf_stub.py PORT SONGS_DIR CACHE_DIR REPORTS_FILE
A song with "Dance, Dance" in its name has NO words (what the word finder saves when none can be found)."""
import importlib.util, json, os, sys, threading, time
port, songs, cache, rfile = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
sys.argv = ["wordfinder.py"]
spec = importlib.util.spec_from_file_location("wf", os.environ.get("WF", "/home/claude/barkaoke/karaoke-pc/wordfinder.py"))
wf = importlib.util.module_from_spec(spec); spec.loader.exec_module(wf)
wf.CFG["cache"], wf.REPORTS_FILE = cache, rfile
wf.fixable = lambda: []          # (no song is held back for a voice fix in this rig: the songs here have made-up words)
os.makedirs(cache, exist_ok=True)
NOWORDS = os.environ.get("NOWORDS", "Dance, Dance")      # a song whose name has this in it has no words (for the ticker's tests)
def save(base, shift=0.0, **more):
    c = {"v": wf.VERSION, "status": "ready", "source": "lrclib", "via": "voice", "retry": wf.RETRY, "shift": 0,
         "lines": [[round(5 + 4 * i + shift, 2), "line %d of the song" % i] for i in range(20)]}
    c.update(more); json.dump(c, open(wf.cache_path(base), "w"))
def look():
    seen = {}
    while True:
        for root, _, files in os.walk(songs):
            for f in files:
                if f.endswith(".mp4") and f not in seen:
                    seen[f] = 1
                    if NOWORDS and NOWORDS in f: save(f, status="none", source="", lines=[])        # a song nobody has words for
                    else: save(f)
                    wf.remember(os.path.join(root, f))
                    with wf.LOCK: wf.STATE["files"][f] = "ready"
        # a reported song: its "redo" takes 6 s here, then (a sing-along) its voice timing another 6 s, by "the arcade PC"
        with wf.LOCK: queued = [b for b, st in wf.STATE["files"].items() if st == "queued"]
        for b in queued:
            t = seen.setdefault("q:" + b, time.time())
            if time.time() - t > 6:
                seen.pop("q:" + b); save(b, shift=0.7)
                with wf.LOCK: wf.STATE["files"][b] = "ready"
        for b in list(wf.FA_FIRST):
            if wf.cached(b) and not (wf.cached(b).get("fa")):
                t = seen.setdefault("f:" + b, time.time())
                if time.time() - t > 6:
                    seen.pop("f:" + b); save(b, shift=0.7, fa={"v": wf.FA_V, "use": "lines", "helper": "DESKTOP-0UQJ73T"}); wf.FA_FIRST.remove(b)
        try: wf.reports_step()
        except Exception as e: print("step", e)
        time.sleep(1)
threading.Thread(target=look, daemon=True).start()
wf.HELPER.update(url="http://10.0.0.9:5560", name="DESKTOP-0UQJ73T", device="cuda", seen=time.time() + 1e6)
wf.ThreadingHTTPServer(("127.0.0.1", port), wf.H).serve_forever()
