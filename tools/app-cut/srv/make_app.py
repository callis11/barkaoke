"""One-time cut: the karaoke PCs' own app server (app.py) from the ticker's program (ticker.py).
   python3 make_app.py /path/ticker.py out.py [--report]"""
import ast, re, sys
sys.path.insert(0, "/tmp/cut/srv")
from cutlib import drop_branches, prune, find_func, set_def, get_def
src = open(sys.argv[1], encoding="utf-8").read()
out_path = sys.argv[2]
def sub(old, new, count=1):
    global src
    c = src.count(old)
    assert c == count, "expected %d of %r, found %d" % (count, old[:80], c)
    src = src.replace(old, new)
def rsub(pat, new, count=1, flags=re.S):
    global src
    c = len(re.findall(pat, src, flags))
    assert c == count, "expected %d of /%s/, found %d" % (count, pat[:80], c)
    src = re.sub(pat, new, src, flags=flags)

# 1. requests only the ticker's own page makes
GET_GONE = ("/spotify/callback", "/api/health", "/api/party", "/api/pickem", "/api/mic", "/api/synclog", "/api/extras", "/api/wiring", "/api/tvteams", "/api/state", "/api/frame.png",
            '"/api/pictures"', "/api/teams", "/api/pictures/")
src, n1 = drop_branches(src, ("make_handler", "H", "do_GET") if False else ("make_handler", "do_GET"), lambda t: any(g in t for g in GET_GONE))
src, n2 = drop_branches(src, ("make_handler", "do_POST"), lambda t: "/api/pictures" in t and "/api/image" in t)
POST_GONE = ("/api/state", "/api/party", "/api/pickem", "/api/refresh", "/api/update", "/api/wiring", "/api/panel-check", "/api/test-alert", "/api/load-github", "/api/theme", "/api/pictures/")
src, n3 = drop_branches(src, ("make_handler", "do_POST"), lambda t: any(g in t for g in POST_GONE), in_try=True)
ACT_GONE = ("spotify_login", '"player"', "song_memory", '"music"', '"fill"', "spotify_device", "sing_this", "tv_set", "tv_test", "juke_on", "song_gap", "reset_timing", "mic_sync", "mic_gain",
            "start_delay", '"clean"', "spotify_auto", "spotify_follow", "spotify_disconnect", '"stop"')
src, n4 = drop_branches(src, ("make_handler", "do_POST"), lambda t: any(g in t for g in ACT_GONE), in_try=True, in_branch='"/api/karaoke"')
rsub(r"""                    if j\.get\("action"\) == "load":\n.*?                    ctl\.update\(\{\}\)\n                    return self\.send\(200, KARAOKE\.view\(\)\)\n""",
     """                    return self.send(400, {"error": "Unknown karaoke button"})\n""")
print("branches removed: GET %d, upload %d, POST %d, karaoke actions %d" % (n1, n2, n3, n4))
open(out_path, "w", encoding="utf-8").write(src)


# 2. the request handling: only this PC's player behind it (no ticker, no Spotify connection, no LED sign)
sub("def make_handler(ctl, feed):", "def make_handler():")
sub("def start_web(ctl, feed, port):", "def start_web(port):")
sub("make_handler(ctl, feed))", "make_handler())")
sub("KARAOKE.view()", "app_view()", src.count("KARAOKE.view()"))
sub("                    ctl.update({})\n", "", src.count("                    ctl.update({})\n"))
sub("            self.send(200, ctl.as_dict())\n", '            self.send(404, {"error": "not found"})\n')
sub("""                for tag in (b'apple-mobile-web-app-title" content="Bar Ticker"', b'application-name" content="Bar Ticker"', b"<title>Bar Ticker</title>"):
                    page = page.replace(tag, tag.replace(b"Bar Ticker", b"Bar Ticker Pi"))
""", "")
sub("""                # the Pi's copy says "Bar Ticker Pi" on the home screen and tab; the shared demo page keeps "Bar Ticker"\n""", "")
sub("""                if name == "manifest.json":
                    body = body.replace(b'"Bar Ticker"', b'"Bar Ticker Pi"')
""", "")
sub("""            if self.path.startswith("/api/tvteams"):
                self.send_header("Access-Control-Allow-Origin", "*")      # the karaoke PC page reads this
""", "")
# songs (GET): the player's line and search, or "karaoke is off"
rsub(r"""                if q\.get\("genre"\):\n                    try:\n                        return self\.send\(200, \{"results": SPOTIFY\.genre.*?\n                if PIKARAOKE\.active\(\):""",
     """                if PIKARAOKE.active():""")
rsub(r"""                if q\.get\("q"\):\n                    try:\n                        return self\.send\(200, \{"results": SPOTIFY\.search\(.*?return self\.send\(400, \{"error": str\(e\)\}\)\n                if STANDIN\[0\]:[^\n]*\n                    juke = SPOTIFY\.cfg\.get\("mode"\) == "jukebox" and SPOTIFY\.cfg\.get\("music_on", True\)[^\n]*\n""",
     """                juke = MUSIC.get("mode") == "jukebox" and MUSIC.get("music_on", True)    # Jukebox on the PC or No music: no line to join
""")
rsub(r"""                    return self\.send\(200, \{"ok": False, "requests": \[\], "now": None, "singer": None, "each": REQUESTS_EACH, "spq": \[\],\n(.*?else \["The music is off right now", "Ask the host to turn karaoke on\."\]\}\))\n                SPOTIFY\.peek_until = time\.time\(\) \+ 30\n                st = SPOTIFY\.status\(\)\n.*?"faves": PLAYS\.faves\(\), "tonight": PLAYS\.tonight\(\), "asked": PLAYS\.asked\(\)\}\)\n            elif path == "/api/wf":""",
     lambda m: '                self.send(200, {"ok": False, "requests": [], "now": None, "singer": None, "each": REQUESTS_EACH, "spq": [],\n' + m.group(1).replace("                                           ", "                                ") + '\n            elif path == "/api/wf":')
sub('"pk": True, "app": PIKARAOKE.app})', '"pk": True, "app": "barkaoke"})')
sub('"pk": True, "app": PIKARAOKE.app, "mode": "pikaraoke"', '"pk": True, "app": "barkaoke", "mode": "pikaraoke"')
# karaoke (GET)
rsub(r"""                if q\.get\("q"\):\n                    try:\n                        return self\.send\(200, \{"results": lrclib_search\(.*?                SPOTIFY\.peek_until = time\.time\(\) \+ 30[^\n]*\n                v = app_view\(\)\n                if v\.get\("spotify", \{\}\)\.get\("connected"\):\n                    v\["spotify"\]\["spq"\] = SPOTIFY\.spotify_queue\(\)\n                self\.send\(200, v\)\n""",
     """                self.send(200, app_view())\n""")
rsub(r"""            elif path == "/api/karaoke":\n                q = dict\([^\n]*\n                self\.send\(200, app_view\(\)\)""", """            elif path == "/api/karaoke":\n                self.send(200, app_view())""")
# songs (POST)
rsub(r"""                if path == "/api/songs":                   # add a request to the bar's Spotify queue / skip\n.*?                    return self\.send\(200, \{"ok": True, "requests": SPOTIFY\.status\(\)\["requests"\]\}\)\n""",
     """                if path == "/api/songs":                   # a guest's pick goes in the player's line, or comes back out
                    j = json.loads(body or b"{}")
                    try:
                        if not PIKARAOKE.active():
                            raise ValueError("Karaoke is off right now. Ask the host to turn it on.")
                        if j.get("action") in ("skip", "remove", "next", "vote", "vote_skip"):
                            raise ValueError("That button is for the jukebox, and there is none on this PC.")
                        if j.get("action") == "unpick":      # a guest takes their own song back out of the line
                            PIKARAOKE.unpick(j.get("who"), j.get("id"))
                        else:
                            PIKARAOKE.request(j.get("who"), j)
                            PIKARAOKE.poll(with_queue=True)
                        return self.send(200, {"ok": True, "pk": True, "requests": PIKARAOKE.guest_line()})
                    except ValueError as e:
                        return self.send(400, {"error": str(e)})
                    except OSError as e:
                        return self.send(502, {"error": "Couldn't reach the karaoke PC: " + str(e)[:60]})
""")
# the music choice: Karaoke on the TV / Jukebox on the PC / No music. The page does the rest with pc_jukebox, pc_quiet, pc_out.
rsub(r"""                    if j\.get\("action"\) == "mode":[^\n]*\n.*?                        SPOTIFY\.save\(\)\n                        standin_mode_keep\(\)[^\n]*\n                        return self\.send\(200, app_view\(\)\)\n""",
     """                    if j.get("action") == "mode":                # 🎤 Karaoke on the TV / 💻 Jukebox on the PC / 🔇 No music
                        m = j.get("mode")
                        if m == "off":
                            MUSIC["music_on"] = False
                            if MUSIC.get("mode") == "pikaraoke":
                                MUSIC["mode"] = "karaoke"                     # (what "off" has always been saved as)
                        else:
                            MUSIC["mode"], MUSIC["music_on"] = ("jukebox" if m == "jukebox" else "pikaraoke"), True
                        music_keep()
                        return self.send(200, app_view())
""")
sub('''w = j.get("what") or ("karaoke" if SPOTIFY.cfg.get("mode") == "pikaraoke" or STANDIN[0] else "spotify")''', '''w = j.get("what") or "karaoke"''')
# trivia: no Name That Tune (it plays through the ticker's Spotify)
rsub(r"""                    if act == "devices":[^\n]*\n                        try:\n[^\n]*\n                        except Exception:\n[^\n]*\n""", "")
rsub(r"""                    elif act == "start" and j\.get\("tune"\):[^\n]*\n.*?                        GAME\.start\(pool, j\.get\("rounds"\), j\.get\("secs"\), j\.get\("sets"\)\)\n""", "")
sub("GAME.start(feed.game_pool(", "GAME.start(game_pool(")
sub('            elif path == "/remote" and STANDIN[0]:', '            elif path == "/remote":')
sub('            if path == "/api/input" and STANDIN[0]:', '            if path == "/api/input":')
rsub(r"                if STANDIN\[0\]:[^\n]*\n                    page = self\.page_body\(page\)\n", "                page = self.page_body(page)\n", 3)
open(out_path, "w", encoding="utf-8").write(src)
print("step 2 ok")

# 3. the player's side: one player, always Bar Karaoke, always on this same PC; no LED words to line up
src = open(out_path, encoding="utf-8").read()
sub('        self.seen_at, self.driving, self.source, self.app = 0.0, False, "", ""\n', "        self.seen_at = 0.0\n")
src = set_def(src, "PiKaraoke.active", '''    def active(self):
        """Is tonight's music karaoke (not Jukebox on the PC, not No music)?"""
        return MUSIC.get("mode") == "pikaraoke"''')
src = set_def(src, "PiKaraoke.named", '''    def named(self):
        return "http://127.0.0.1:5555"                    # the player on this same PC''')
src = set_def(src, "PiKaraoke.base", '''    def base(self):
        return "http://127.0.0.1:5555"''')
src = set_def(src, "PiKaraoke.search", '''    def search(self, q, kind="video"):
        """Songs for a guest (or the owner): karaoke version or music video, songs already on the PC first."""
        j = json.loads(self.call("/api/search?kind=%s&q=%s" % ("video" if kind == "video" else "karaoke", urllib.parse.quote(q)), timeout=60) or b"{}")
        return self.rows(j)''')
src = set_def(src, "PiKaraoke.search_pk", None)
sub('''        if self.app != "barkaoke":
            raise ValueError("The karaoke PC isn't running our player")
        try:
            j = json.loads(self.call("/api/alts?id="''', '''        try:
            j = json.loads(self.call("/api/alts?id="''')
src = set_def(src, "PiKaraoke.guest_line", '''    def guest_line(self):
        """Who's up next, with the songs still downloading, for the guests' page."""
        return [{"who": str(q.get("user") or ""), "track": str(q.get("song") or q.get("title") or ""), "uri": "",
                 "id": q.get("id"), "getting": q.get("status") == "getting", "kind": q.get("kind"),
                 "ready_in": self.left(q.get("ready_in")), "starts_in": self.left(q.get("starts_in")),
                 "progress": q.get("progress") or 0, "words_in": self.left(q.get("words_in")), "failed": q.get("status") == "failed"}
                for q in self.queue if isinstance(q, dict)]''')
req = get_def(src, "PiKaraoke.request")
a, b = req.index('        if self.app == "barkaoke" and j.get("yt"):'), req.index("        elif j.get(\"pk_song\"):")
new_req = (req[:a] + '        if not j.get("yt"):\n            raise ValueError("Pick a song")\n' +
           "\n".join(l[4:] if l.startswith("            ") else l for l in req[a:b].rstrip("\n").split("\n")[1:]) + "\n")
src = set_def(src, "PiKaraoke.request", new_req)
poll = get_def(src, "PiKaraoke.poll")
a, b = poll.index("            # WHICH PLAYER IS IT"), poll.index("            return n\n        except Exception as e:")
src = set_def(src, "PiKaraoke.poll", (poll[:a] + "            self.push_hits()\n" + poll[b:]).replace('"""Ask PiKaraoke what\'s playing (and what\'s next). None = can\'t reach it."""', '"""Ask the player what\'s playing (and who\'s next). None = can\'t reach it."""'))
sub('"words": self.words_on(), "where": self.where(), "driving": self.driving, "note": self.note, "source": self.source, "offset": round(self.pc_offset() if self.pc_timed() else self.offset(), 2), ',
    '"words": False, "note": self.note, ')
sub('                "app": self.app,\n', '                "app": "barkaoke",                                # (for a page opened before Jan 2027: it asked which player this is)\n')
act = get_def(src, "PiKaraoke.act")
pieces = re.split(r"\n(?=        (?:if|elif|else)\b)", act)
keep = [pieces[0]]
for p in pieces[1:]:
    if re.match(r'        (?:if|elif) a == "pk_(url|words|where|nudge|offset|prep)"', p):
        continue
    keep.append(p)
keep[1] = re.sub(r"^        elif\b", "        if", keep[1])
src = set_def(src, "PiKaraoke.act", "\n".join(keep))
# following the player: what's playing and who's in line, and each song sung counts for the Top 10
src = set_def(src, "pikaraoke_loop", '''def player_loop():
    """Follow the player on this PC: what's playing and who's in line (for the app and the guests' page). Each song
    somebody picked counts once for this place's Top 10 (both versions = one song; the open mic's own songs don't)."""
    tick = 0
    while True:
        try:
            if not PIKARAOKE.active():
                PIKARAOKE.note = ""
                time.sleep(2)
                continue
            n = PIKARAOKE.poll(with_queue=(tick % 3 == 0))
            tick += 1
            name = (n or {}).get("now_playing")
            if n and name and n.get("now_playing_position") is not None and not n.get("open_mic"):
                try:
                    tr, ar, _ = pk_split(name)
                    PLAYS.seen({"id": "pk:" + re.sub(r"\\W+", "", (tr + "|" + ar).lower()), "track": tr, "artist": ar,
                                "playing": not n.get("is_paused"), "pos": float(n["now_playing_position"])}, n.get("now_playing_user"))
                except Exception:
                    pass
            time.sleep(2.5 if n is not None else 3)
        except Exception as e:
            print("player loop:", e, file=sys.stderr)
            time.sleep(3)''')
vol = get_def(src, "volume")
a = vol.index('    if what == "spotify":')
src = set_def(src, "volume", vol[:a].replace('''    """One volume control for the phone: what = "karaoke" (the karaoke PC's player), "spotify" (the jukebox, on the
    PC or the TV) or "tv" (the Fire TV itself). step +1/-1 = 1 % (one press for the TV), 0 = just read; level = 0-100.
    Returns {"what", "level" (None if unknown), "msg"}."""''', '''    """The volume control on the phone: this PC's own volume. step +1/-1 = 1 %, 0 = just read; level = 0-100.
    Returns {"what", "level" (None if unknown), "msg"}."""''') + '    return {"what": what, "level": None, "msg": "Only this PC\'s own volume can be changed from here"}')
# the music choice, kept over restarts
src = set_def(src, "standin_mode_keep", '''def music_keep():
    """Which music this PC is set to (Karaoke / Jukebox on the PC / No music), kept in a small file beside this one.
    The app is restarted by every PC update and starts as karaoke: without this, "No music" came undone by itself and
    the open mic started playing (Andrew, Dec 29). At home the player deletes the file when the ticker is back."""
    try:
        with open(MUSIC_FILE, "w") as fh:
            json.dump({"mode": MUSIC.get("mode"), "music_on": bool(MUSIC.get("music_on", True)), "at": time.time()}, fh)
    except OSError:
        pass''')
src = set_def(src, "standin_mode_load", '''def music_load():
    try:
        with open(MUSIC_FILE) as fh:
            d = json.load(fh)
        # No age limit (there was one of 24 h until Dec 31): a choice older than a day was dropped at the next restart,
        # so "No music" turned back into karaoke and the open mic started in an empty basement at 1:45 am.
        if d.get("mode") in ("pikaraoke", "jukebox", "karaoke"):
            MUSIC["mode"], MUSIC["music_on"] = d["mode"], bool(d.get("music_on", True))
    except (OSError, ValueError, TypeError):
        pass''')
src = set_def(src, "standin_mode_forget", '''def music_forget():
    try:
        os.remove(MUSIC_FILE)
    except OSError:
        pass''')
sub('STANDIN_MODE = os.path.join(HERE, "standin-mode.json")\n', '''MUSIC_FILE = os.path.join(HERE, "standin-mode.json")      # (the name it has had since this was "the ticker's stand-in")
MUSIC = {"mode": "pikaraoke", "music_on": True}            # "pikaraoke" = karaoke on the TV, "jukebox" = Jukebox on the PC


def app_view():
    """What the phone app paints from: tonight's music choice and the player's state."""
    mode = MUSIC.get("mode")
    return {"on": False, "standin": True, "pikaraoke": PIKARAOKE.status(),      # ("on", "standin", "juke_on", "follow": only a page left open since before PC version 186 reads them)
            "spotify": {"mode": mode, "music_on": bool(MUSIC.get("music_on", True)) and mode != "pikaraoke", "juke_on": "pc", "follow": False}}


def game_pool(kinds, level="mix", kids=False, need=10):
    """Questions for a trivia game, by topic and difficulty (1 easy, 2 medium, 3 hard). Kids = only the kid-friendly
    ones. If a level is too thin for the game, the next-closest level fills in. None picked = a mix of everything."""
    trivia = load_trivia()
    if kids:
        return [q for q in trivia if q.get("kid") and q.get("choices")]
    kinds = set(kinds or [])
    pool = [q for q in trivia if q.get("choices") and (not kinds or (q.get("cat") in kinds) or ("SPORTS" in kinds and not q.get("game")))]
    want = {"easy": 1, "medium": 2, "hard": 3}.get(level)
    if not want:
        return pool
    exact = [q for q in pool if q.get("lvl", 2) == want]
    if len(exact) >= need:
        return exact
    near = sorted((q for q in pool if q.get("lvl", 2) != want), key=lambda q: abs(q.get("lvl", 2) - want))
    return exact + near[:need - len(exact)]
''')
# 4. one way to start
main_at = src.index('\nif __name__ == "__main__":')
src = src[:main_at] + '''
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, help="the port the phone app and the guests' page are served on (default 8080)")
    ap.add_argument("--standin", action="store_true", help="(ignored: an older player starts this program with it)")
    args = ap.parse_args()
    music_load()                                           # Jukebox on the PC / No music, if that was picked here
    threading.Thread(target=player_loop, daemon=True).start()
    start_web(args.port or 8080)
    quiet = 0
    while True:                                            # at home: bow out once the ticker is back (it hosts the app then);
        time.sleep(30)                                     # anywhere: stop when the player is gone
        try:
            with urllib.request.urlopen("http://127.0.0.1:5555/api/standin", timeout=5) as r:
                quiet = 0
                if json.loads(r.read() or b"{}").get("ticker_up"):
                    music_forget()                         # the ticker decides again; next time starts as karaoke
                    os._exit(0)
        except Exception:
            quiet += 1
            if quiet >= 6:
                os._exit(0)
'''
open(out_path, "w", encoding="utf-8").write(src)
pruned, removed = prune(src)
open(out_path.replace(".py", "-pruned.py"), "w", encoding="utf-8").write(pruned)
print("after pruning: %d lines (from %d); removed %d definitions" % (pruned.count(chr(10)), src.count(chr(10)), len(removed)))
tree = ast.parse(pruned)
big = sorted(((n.end_lineno - n.lineno + 1, ("class " if isinstance(n, ast.ClassDef) else "") + n.name) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))), reverse=True)
print("biggest left:", " ".join("%s(%d)" % (b, a) for a, b in big[:40]))

# 5. tidy what the cut left: start from the pruned program
from cutlib import reach_prune
src, _ = reach_prune(src); src, _ = prune(src); src, _ = reach_prune(src)
# the header
a, b = src.index('"""\nParlayLabs Bar Ticker'), src.index("import argparse")
src = src[:a] + '''"""Bar Karaoke: the karaoke PC's own phone app.

Serves the phone app (/) and the guests' page (/play) from the karaoke PC itself and passes their buttons on to
the player on the same PC (barkaoke.py, port 5555). It also runs the trivia game, keeps the Top 10 of what was
sung here, and, on a travelling player ("Karaoke Go"), the admin PIN.

Started and stopped by the player. By hand:   python app.py --port 8080

It began as the ticker's own program run with --standin (callis11/bar-ticker, ticker.py). Since PC version 186
(Jan 1, 2027) it is this program: the karaoke parts only, and it belongs to the karaoke project. Nothing here needs
a ticker, a Spotify connection or an LED sign.
"""
''' + src[b:]
sub("import argparse, colorsys, html, io, json, math, os, random, re, subprocess, sys, tempfile, time, threading, urllib.parse, urllib.request\nfrom datetime import datetime, timedelta\nfrom http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\nfrom PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageSequence\nimport pictures\n",
    "import argparse, html, json, os, random, re, sys, time, threading, urllib.parse, urllib.request\nfrom http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n")
src = re.sub(r"\ntry:[^\n]*# which version is running[^\n]*\n    CODE_VER = subprocess\.run.*?\nexcept Exception:\n    CODE_VER = \"\"\n", "\n", src, flags=re.S)
# where this is: at home ("Basement") or a travelling player with its own name and an admin PIN. The player says so when it starts this.
a, b = src.index("STANDIN = [False]"), src.index("\n\n", src.index("    return PLACE\n"))
src = src[:a] + '''PLACE = {"at": 0.0, "name": "Basement", "traveller": False, "fixed": False}


def place():
    """Where this app is running. At home: "Basement". On a travelling player ("Karaoke Go"): its own name, its own
    Top 10 (plays.json here only ever holds what was sung on this PC) and an admin page behind a PIN. The player
    says which when it starts this program (--place); started without it (by hand, or by a player from before
    PC version 186), the player is asked, every minute."""
    if not PLACE["fixed"] and time.time() - PLACE["at"] > 60:
        PLACE["at"] = time.time()
        try:
            t = json.loads(PIKARAOKE.call("/api/info", timeout=3) or b"{}").get("travel")
            if t:
                nm = re.sub(r"[-_ ]+", " ", str(t.get("name") or "")).strip().title()
                PLACE.update(name=nm or "Karaoke Go", traveller=True)
            else:
                PLACE.update(name="Basement", traveller=False)
        except Exception:
            PLACE["at"] = time.time() - 50                     # the player isn't answering yet: ask again in 10 s
    return PLACE''' + src[b:]
sub("standin_place()", "place()", src.count("standin_place()"))
sub('    return bool(STANDIN[0] and place()["traveller"])', '    return bool(place()["traveller"])')
# the handler's leftovers
rsub(r"# ---- the app's health line.*?\ndef health_note\(path, ms\):\n.*?\n\n\n", "")
rsub(r"        def handle_one_request\(self\):[^\n]*\n.*?health_note\(p, \(time\.time\(\) - t\) \* 1000\)\n\n", "")
rsub(r"        def upload\(self, n\):\n.*?\n\n(?=        def do_POST)", "")
sub('''            \"\"\"A stand-in's pages say where they are: <body class="standin [traveller]" data-place="Karaoke Go">.\"\"\"''',
    '''            \"\"\"The pages say where they are: <body data-place="Karaoke Go">, with class="traveller" on a travelling player.\"\"\"''')
sub('''            tag = '<body class="standin%s" data-place="%s">' % (" traveller" if pl["traveller"] else "", html.escape(pl["name"], quote=True))''',
    '''            tag = '<body%s data-place="%s">' % (' class="traveller"' if pl["traveller"] else "", html.escape(pl["name"], quote=True))''')
sub('STATIC_FILES = {"fonts/BarlowCondensed-Bold.ttf": "font/ttf", "fonts/Oswald-SemiBold.ttf": "font/ttf", "icon-32.png"', 'STATIC_FILES = {"icon-32.png"')
rsub(r"# My teams, per league.*?\n    return None, None\n\n\n", "")
rsub(r'PIC_DIR       = os\.path\.join\(HERE, "pictures"\)[^\n]*\n', "")
# the start
sub('''    ap.add_argument("--standin", action="store_true", help="(ignored: an older player starts this program with it)")
    args = ap.parse_args()
''', '''    ap.add_argument("--place", help='where this PC is, from the player: "home", or "travel:<name>" on a travelling player (its admin PIN is on)')
    ap.add_argument("--standin", action="store_true", help="(ignored: a player from before PC version 186 starts this program with it)")
    args = ap.parse_args()
    if args.place:
        t = args.place.startswith("travel")
        nm = re.sub(r"[-_ ]+", " ", args.place.partition(":")[2]).strip().title()
        PLACE.update(fixed=True, traveller=t, name=(nm or "Karaoke Go") if t else "Basement")
''')
src, _ = reach_prune(src); src, _ = prune(src)
src = re.sub(r"\n{4,}", "\n\n\n", src)
open(out_path, "w", encoding="utf-8").write(src)
print("final:", src.count(chr(10)), "lines")

# 5b. the word finder, asked for the phone: the playing song's words and report card, "words were off", the list
src = set_def(src, "PiKaraoke.wf", """    def wf(self, q):
        \"\"\"The word finder's port on this PC, asked on the phone's behalf: a phone can always reach this app, not always
        that port. (On a travelling player the player itself answers there, and asks home.) q = the request's own
        ?name=value pairs, values still as sent:
          words=<title>    the words and the report card of the song that is playing
          redo=<file>      "words were off": the song goes on the list and is done again
          reports=1        the list of reported songs;  mark=ok|off|drop&file=<file>  a person's word on one of them
          (nothing)        the report cards
        Raises when it doesn't answer within 20 s.\"\"\"
        if q.get("redo"):
            path = "/redo?file=" + q["redo"] + "&from=" + urllib.parse.quote(place()["name"])
        elif q.get("words"):
            path = "/words?title=" + q["words"]
        elif q.get("mark") and q.get("file"):
            path = "/reports?mark=%s&file=%s" % (re.sub(r"\\W", "", q["mark"]), q["file"])
        elif q.get("reports"):
            path = "/reports"
        else:
            path = "/status?grades=1"
        url = "http://127.0.0.1:%d%s" % (int(self.cfg.get("words_port", 5556)), path)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bar-ticker"}), timeout=20) as r:
            return json.loads(r.read() or b"null")""")
sub("""            elif path == "/api/wf":                       # the karaoke PC's report cards, fetched for the phone
                q = dict(kv.split("=", 1) for kv in self.path.split("?", 1)[1].split("&") if "=" in kv) if "?" in self.path else {}
                try:""", """            elif path == "/api/wf":                       # the word finder, asked for the phone (see Player.wf)
                q = dict(kv.split("=", 1) for kv in self.path.split("?", 1)[1].split("&") if "=" in kv) if "?" in self.path else {}
                if (q.get("redo") or q.get("mark")) and admin_gate() and not self.is_admin():
                    return self.send(403, {"error": "Admin PIN needed", "admin": True})     # (a travelling player: these are the admin's)
                try:""")
# 6. last tidy: methods for a ticker's LED words, orphaned section comments, names
for m in ("is_home", "where", "offset", "pc_offset"):
    src = set_def(src, "PiKaraoke." + m, None)
rsub(r'    FALLBACK_IP = "192\.168\.4\.100"[^\n]*\n', "")
rsub(r"    PC_LEAD = 0\.0[^\n]*\n(?:\s+#[^\n]*\n)*", "")
sub("from collections import deque\n", "")
# section headings: the ticker's are gone with their sections; these are the app's own
L = src.split("\n"); out = []; i = 0
while i < len(L):
    if L[i].startswith("# ---"):
        j = i + 1
        while j < len(L) and L[j].startswith("#"): j += 1
        i = j; continue
    out.append(L[i]); i += 1
src = "\n".join(out)
rsub(r"# Spotify: follow what's playing \(song \+ how far in\)[^\n]*\n", "", count=len(re.findall(r"# Spotify: follow what's playing \(song \+ how far in\)[^\n]*\n", src)))
def heading(before, text):
    global src
    assert src.count("\n" + before) == 1, before
    src = src.replace("\n" + before, "\n\n# ---------------- " + text + " ----------------\n" + before, 1)
heading("TRIVIA_FILE = ", "trivia: the questions")
heading("PLAYS_FILE = ", "the Top 10: what was sung here")
heading("PLACE = {", "where this is: at home, or a travelling player with an admin PIN")
heading("class PiKaraoke:", "the player on this PC (barkaoke.py, port 5555)")
heading("MUSIC_FILE = ", "tonight's music: Karaoke on the TV / Jukebox on the PC / No music")
heading("STATIC_FILES = ", "the pages and their buttons")
sub('                    if str(j.get("action", "")).startswith("pk_"):      # PiKaraoke: address, words, skip, pause, volume, timing', '                    if str(j.get("action", "")).startswith("pk_"):      # the player: skip, pause, the line, wrong version, volume')
sub("        # without the sound controls (older version, plain PiKaraoke) falls back to the player's volume.", "        # whose sound controls don't answer falls back to the player's own volume.")
src = re.sub(r"\bPIKARAOKE\b", "PLAYER", src); src = re.sub(r"\bPiKaraoke\b", "Player", src)
sub('headers={"User-Agent": "bar-ticker"', 'headers={"User-Agent": "bar-karaoke-app"', src.count('headers={"User-Agent": "bar-ticker"'))
sub('        """Put the join screen on the ticker (people can join any time, even before this)."""', '        """Put the join screen up on the TV (people can join any time, even before this)."""')
sub('            elif path == "/api/songs":                   # song requests: search Spotify / see the line', '            elif path == "/api/songs":                   # the guests\' page: search for a song / see the line')
# Windows reads a text file as cp1252 unless told: three questions came out as "PokÃ©mon", "212Â°F", "0Â°C"
sub('json.load(open(TRIVIA_FILE))', 'json.load(open(TRIVIA_FILE, encoding="utf-8"))')
sub('json.load(open(TRIVIA_WEB_FILE))', 'json.load(open(TRIVIA_WEB_FILE, encoding="utf-8"))')
src = re.sub(r"\n{4,}", "\n\n\n", src)
src, _ = reach_prune(src); src, _ = prune(src)
open(out_path, "w", encoding="utf-8").write(src)
print("final:", src.count(chr(10)), "lines")
