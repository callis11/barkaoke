"""The same evening, played against an app server: every request the pages make, in order, answers recorded.
   python3 scenario.py http://127.0.0.1:8101 out.json"""
import json, sys, time, urllib.request, urllib.parse
BASE, OUT = sys.argv[1], sys.argv[2]
log = []
def call(path, body=None, note="", wait=0):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"content-type": "application/json"}, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    except Exception as e:
        code, raw = 0, json.dumps({"error": str(e)[:80]}).encode()
    try: j = json.loads(raw or b"null")
    except ValueError: j = {"_raw": raw[:200].decode("utf-8", "replace")}
    log.append({"what": note or (("POST " if body is not None else "GET ") + path), "sent": body, "code": code, "got": j})
    if wait: time.sleep(wait)
    return j
K = lambda body, note="", wait=0: call("/api/karaoke", body, note or "karaoke " + str(body.get("action")), wait)
S = lambda body, note="", wait=0: call("/api/songs", body, note or "songs " + str(body.get("action", "add")), wait)
G = lambda body, note="", wait=0: call("/api/game", body, note or "game " + str(body.get("action")), wait)
def pick(q, kind):
    r = call("/api/songs?kind=%s&q=%s" % (kind, urllib.parse.quote(q)), note="search %s (%s)" % (q, kind))
    return (r.get("results") or [{}])[0]
# --- what a phone sees before anything happens
call("/api/karaoke", note="view, idle"); call("/api/songs", note="guest view, idle"); call("/api/game", note="game view, idle"); call("/api/admin", note="admin?")
call("/api/songs?ready=1", note="ready songs"); K({"action": "pc_info"}); K({"action": "om"}); K({"action": "pc_audio"}); K({"action": "pc_corner"}); K({"action": "vol"})
# --- guests pick songs
a = pick("nine ball", "video"); b = pick("dance dance", "karaoke"); c = pick("3am", "video"); d = pick("love story", "video")
S(dict(a, who="Andrew"), "Andrew adds Nine Ball", 1); S(dict(b, who="Allie"), "Allie adds Dance Dance", 1); S(dict(c, who="Tristan"), "Tristan adds 3AM", 1)
S(dict(d, who="Andrew"), "Andrew adds a 2nd", 1); S(dict(c, who="Andrew"), "Andrew tries a 3rd (over the limit)"); S({"who": ""} | dict(c), "no name"); S({"who": "Zed"}, "no song")
S({"action": "vote", "who": "x", "uri": "y"}, "a jukebox button")
time.sleep(14)
v = call("/api/karaoke", note="view, playing"); call("/api/songs", note="guest view, playing")
q = (v.get("pikaraoke") or {}).get("queue") or []
ids = {x["user"]: x["id"] for x in q}
log.append({"what": "line (who)", "got": [x.get("user") for x in q]})
# --- the owner's buttons
K({"action": "pk_pause"}, wait=1); call("/api/karaoke", note="view, paused"); K({"action": "pk_pause"}, "pk_pause (resume)", 1)
K({"action": "pk_up", "id": ids.get("Tristan")}, wait=1); K({"action": "pk_remove", "id": ids.get("Allie")}, wait=1)
alts = K({"action": "pk_alts", "id": ids.get("Tristan")})
alt = next((x for x in (alts.get("alts") or []) if not x.get("chosen")), None)
if alt: K({"action": "pk_swap", "id": ids.get("Tristan"), "yt": alt["yt"], "title": alt["title"], "channel": alt.get("channel", ""), "secs": alt.get("secs", 0)}, wait=2)
S({"action": "unpick", "who": "Nobody", "id": ids.get("Tristan")}, "a stranger tries to take Tristan's song"); S({"action": "unpick", "who": "Andrew", "id": [x["id"] for x in q if x["user"] == "Andrew"][-1] if [x for x in q if x["user"] == "Andrew"] else None}, "Andrew takes his 2nd back", 1)
K({"action": "pk_switch"}, wait=3); K({"action": "pk_restart"}, wait=2); K({"action": "pk_fave_hide", "uri": "nope"})
K({"action": "vol", "level": 55}); K({"action": "vol", "step": 1}); K({"action": "vol", "what": "tv", "step": 1}); K({"action": "pk_vol", "level": 70})
K({"action": "pk_skip"}, wait=3); call("/api/karaoke", note="view, after skip")
# --- the music choice
K({"action": "mode", "mode": "jukebox"}); K({"action": "pc_jukebox", "on": True}); K({"action": "pc_out", "kind": "jack"}); call("/api/songs", note="guest view, jukebox on the PC"); S(dict(a, who="Late"), "a guest adds during jukebox")
K({"action": "mode", "mode": "off"}); K({"action": "pc_jukebox", "on": False}); K({"action": "pc_quiet"}); call("/api/songs", note="guest view, no music"); call("/api/karaoke", note="view, no music")
K({"action": "mode", "mode": "pikaraoke"}); K({"action": "pc_out", "kind": "hdmi"}); time.sleep(4); call("/api/karaoke", note="view, karaoke again")
K({"action": "om", "on": True}); K({"action": "om", "on": False}); K({"action": "pc_wifi"}); K({"action": "pc_mouse", "dx": 1, "dy": 1}); K({"action": "pc_corner", "on": False})
K({"action": "nonsense"}); K({"action": "pk_nonsense"})
call("/api/wf?x=1", note="report cards"); call("/api/input", {"k": "x"}, "remote input")
# --- trivia
G({"action": "teams", "n": 2}); G({"action": "open"}); p1 = G({"action": "join", "name": "Ann"}).get("pid"); p2 = G({"action": "join", "name": "Bob"}).get("pid"); G({"action": "join", "name": ""}, "join with no name")
G({"action": "team", "pid": p1, "team": 1}); G({"action": "start", "rounds": 3, "secs": 10, "sets": 1, "level": "easy", "kinds": ["Movies"]}, wait=6)
call("/api/game?pid=%s" % p1, note="game view, a question up (player)"); G({"action": "answer", "pid": p1, "choice": 0}); G({"action": "answer", "pid": p2, "choice": 1}); time.sleep(2)
call("/api/game", note="game view, answered (host)"); G({"action": "next"}); G({"action": "end"}); G({"action": "clear"}); call("/api/game", note="game view, ended")
call("/nothing", note="a page that isn't there"); call("/api/state", note="the ticker's state page"); call("/api/party", note="the ticker's party page")
K({"action": "pk_skip"}, "skip what's left", 2); K({"action": "pk_skip"}, "skip again", 2)
json.dump(log, open(OUT, "w"), indent=1, ensure_ascii=False)
print(len(log), "steps recorded ->", OUT)
