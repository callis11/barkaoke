"""The "words were off" list, on the real word finder loaded as a module (no video work: the songs' saved words are
written by the test, the way the usual work would save them)."""
import importlib.util, json, os, shutil, sys, time, threading, urllib.request, urllib.parse
shutil.rmtree("/tmp/wf/cache", ignore_errors=True)                # a clean start every run: nothing left from the last one
for old in ("/tmp/wf/reports.json",):
    if os.path.exists(old): os.remove(old)
sys.argv = ["wordfinder.py"]
spec = importlib.util.spec_from_file_location("wf", sys.argv[1] if False else os.environ.get("WF", "/home/claude/barkaoke/karaoke-pc/wordfinder.py"))
wf = importlib.util.module_from_spec(spec); spec.loader.exec_module(wf)
wf.CFG["cache"] = "/tmp/wf/cache"; wf.REPORTS_FILE = "/tmp/wf/reports.json"; wf.log = lambda *a: None
SING, KAR = "Zach Bryan - Nine Ball (Official Music Video)---ZBnineBall01.mp4", "Fall Out Boy - Dance, Dance (Karaoke Version)---FOBdanceDaK1.mp4"
wf.is_video = lambda p: "Karaoke" not in os.path.basename(p)
wf.is_video_name = lambda b: "Karaoke" not in b
os.makedirs("/tmp/wf/songs", exist_ok=True)
for b in (SING, KAR): open("/tmp/wf/songs/" + b, "wb").write(b"x")
def save(base, shift=0.0, **more):
    c = {"v": wf.VERSION, "status": "ready", "source": "lrclib", "via": "voice", "retry": wf.RETRY, "shift": 0,
         "lines": [[round(5 + 4 * i + shift, 2), "line %d of the song" % i] for i in range(30)]}
    c.update(more); json.dump(c, open(wf.cache_path(base), "w"))
with wf.LOCK:
    wf.STATE["files"] = {SING: "ready", KAR: "ready"}; wf.STATE["paths"] = {SING: "/tmp/wf/songs/" + SING, KAR: "/tmp/wf/songs/" + KAR}
save(SING, fa={"v": wf.FA_V, "use": "lines"}); save(KAR)
srv = wf.ThreadingHTTPServer(("127.0.0.1", 5799), wf.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
def get(path):
    with urllib.request.urlopen("http://127.0.0.1:5799" + path, timeout=10) as r: return json.loads(r.read())
ok = []
def check(name, cond, show=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (("  -> " + str(show)[:150]) if show != "" else ""))
row = lambda f: next((r for r in get("/reports")["rows"] if r["file"] == f), None)
# 1. a report from Karaoke Go
r = get("/redo?file=%s&from=%s" % (urllib.parse.quote(SING), urllib.parse.quote("Karaoke Go")))
check("reporting a song answers ok and says it is listed", r.get("ok") and r.get("listed"), r)
check("its saved words are thrown away and it is first in line", not os.path.exists(wf.cache_path(SING)) and list(wf.STATE["files"])[0] == SING and wf.STATE["files"][SING] == "queued")
check("the row says who reported it and that it is being redone", row(SING)["from"] == ["Karaoke Go"] and row(SING)["state"] == "redoing", row(SING)["say"])
check("the list is kept in a file", json.load(open("/tmp/wf/reports.json"))[0]["file"] == SING)
check("an unknown song is refused", get("/redo?file=nope.mp4").get("ok") is False)
# 2. the usual work saves its words again (no voice timing yet)
save(SING, shift=0.6); wf.STATE["files"][SING] = "ready"
check("words back: the row waits for the voice timing, and the song is first in that line", row(SING)["state"] == "timing" and wf.FA_FIRST[:1] == [SING], row(SING)["say"])
# 3. the helper (arcade PC) is on and the voice timing arrives
wf.HELPER.update(url="http://10.0.0.9:5560", name="DESKTOP-0UQJ73T", device="cuda", seen=time.time())
check("while waiting, the row says the arcade PC does it", "arcade PC" in row(SING)["say"], row(SING)["say"])
save(SING, shift=0.6, fa={"v": wf.FA_V, "use": "lines", "helper": "DESKTOP-0UQJ73T"})
x = row(SING)
check("done: it says who redid it and how far the lines moved", x["state"] == "done" and "arcade PC" in x["say"] and "0.6 s" in x["say"] and x["needs_you"], x["say"])
check("the report cards request carries the list too", get("/status?grades=1").get("reports", {}).get("needs_you") == 1)
# 4. a second report of the same song adds to the count and it goes round again
r = get("/redo?file=%s&from=Basement" % urllib.parse.quote(SING))
check("reported again: one row, count 2, both places", r.get("count") == 2 and row(SING)["from"] == ["Basement", "Karaoke Go"] and len([q for q in get("/reports")["rows"] if q["file"] == SING]) == 1)
save(SING, shift=0.6, fa={"v": wf.FA_V, "use": "lines", "helper": "DESKTOP-0UQJ73T"}); wf.STATE["files"][SING] = "ready"
x = row(SING); check("redone with no change: it says so", x["state"] == "done" and "the same as before" in x["say"], x["say"])
# 5. a person's word
get("/reports?mark=off&file=" + urllib.parse.quote(SING))
check("'still off' on a sing-along sends it to the slow, careful voice timing", row(SING)["state"] == "again" and SING in wf.VA_FIRST and SING in wf.VA_HAND, row(SING)["say"])
save(SING, shift=1.1, va={"v": wf.VA_V, "use": "lines"})
x = row(SING); check("...and the row shows how that came out", x["state"] == "done" and "0.5 s" in x["say"], x["say"])
get("/reports?mark=ok&file=" + urllib.parse.quote(SING))
check("'fixed' closes the row (it stays on the list for two weeks as fixed)", row(SING)["state"] == "closed" and get("/reports")["open"] == 0, row(SING)["say"])
# 6. a karaoke version
get("/redo?file=" + urllib.parse.quote(KAR)); save(KAR, shift=0.0); wf.STATE["files"][KAR] = "ready"
x = row(KAR); check("a karaoke version is redone without voice timing", x["state"] == "done" and "this PC" in x["say"], x["say"])
get("/reports?mark=off&file=" + urllib.parse.quote(KAR))
check("'still off' on a karaoke version reads it again from the start", wf.STATE["files"][KAR] == "queued" and not os.path.exists(wf.cache_path(KAR)), row(KAR)["say"])
wf.STATE["files"][KAR] = "failed"
check("a song that can't be redone says so", row(KAR)["state"] == "failed", row(KAR)["say"])
# 7. the list survives a restart of the word finder
wf.REPORTS.update(rows=[], loaded=False)
check("after a restart the list is read back", len(get("/reports")["rows"]) == 2)
print("%d of %d passed" % (sum(ok), len(ok)))
