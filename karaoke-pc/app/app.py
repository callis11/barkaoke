#!/usr/bin/env python3
"""Bar Karaoke: the karaoke PC's own phone app.

Serves the phone app (/) and the guests' page (/play) from the karaoke PC itself and passes their buttons on to
the player on the same PC (barkaoke.py, port 5555). It also runs the trivia game, keeps the Top 10 of what was
sung here, and, on a travelling player ("Karaoke Go"), the admin PIN.

Started and stopped by the player. By hand:   python app.py --port 8080

It began as the ticker's own program run with --standin (callis11/bar-ticker, ticker.py). Since PC version 186
(Jan 1, 2027) it is this program: the karaoke parts only, and it belongs to the karaoke project. Nothing here needs
a ticker, a Spotify connection or an LED sign.
"""
import argparse, html, json, os, random, re, sys, time, threading, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


HERE = os.path.dirname(os.path.abspath(__file__))


if hasattr(time, "tzset"):
    time.tzset()


# ---------------- trivia: the questions ----------------
TRIVIA_FILE = os.path.join(HERE, "trivia.json")

TRIVIA_WEB_FILE = os.path.join(HERE, "trivia_web.json")   # sports questions pulled from free trivia sites (grows over time)


def load_trivia():
    try:
        qs = [q for q in json.load(open(TRIVIA_FILE, encoding="utf-8")) if q.get("q") and q.get("a")]
    except (OSError, ValueError):
        qs = []
    try:
        qs += [q for q in json.load(open(TRIVIA_WEB_FILE, encoding="utf-8")) if q.get("q") and q.get("a")]
    except (OSError, ValueError):
        pass
    random.Random(int(time.time() // 86400)).shuffle(qs)   # a new order every day
    return qs


GAME_REVEAL = 9          # seconds after each question: answer (first half), then the scores
GAME_GO = 4              # "get ready" before the first question
GAME_BREAK = 25          # scores between rounds (the host can start the next round sooner)


TEAMS = [("RED", (255, 70, 70)), ("BLUE", (60, 150, 255)), ("GREEN", (40, 215, 95)), ("GOLD", (255, 190, 0))]


class TriviaGame:
    """One game at a time. Everything runs off the clock, so the display and the phones always agree."""

    def __init__(self):
        self.lock = threading.Lock()
        self.teams = 0                                   # 0 = everyone for themselves, or 2-4 teams
        self.state, self.players, self.qs, self.n = "off", {}, [], 0
        self.rounds, self.secs, self.t0, self.answers, self.last = 10, 20, 0.0, {}, {}
        self.sets = 1                                    # rounds; self.rounds = questions in each round

    # ---- host (the main phone page) ----
    def open(self):
        """Put the join screen up on the TV (people can join any time, even before this)."""
        with self.lock:
            self.state, self.answers, self.last, self.n = "lobby", {}, {}, 0

    def clear_players(self):
        with self.lock:
            self.players = {}

    def set_teams(self, n):
        """Solo (0) or 2-4 teams. Players already in are spread out evenly; they can switch on their phone."""
        n = int(n or 0)
        n = n if n in (2, 3, 4) else 0
        with self.lock:
            self.teams = n
            if n:
                counts = [0] * n
                for p in self.players.values():
                    if p.get("team") is not None and p["team"] < n:
                        counts[p["team"]] += 1
                for p in self.players.values():
                    if p.get("team") is None or p["team"] >= n:
                        t = counts.index(min(counts)); p["team"] = t; counts[t] += 1

    def pick_team(self, pid, t):
        with self.lock:
            if pid in self.players and self.teams and 0 <= int(t) < self.teams and self.state in ("off", "lobby", "go", "break"):
                self.players[pid]["team"] = int(t)
                return True
        return False

    def team_board(self):
        """Teams ranked by their average score (fair when one team has more people), plus each team's best player."""
        out = []
        for t in range(self.teams):
            mem = [p for p in self.players.values() if p.get("team") == t]
            if not mem:
                continue
            tot = sum(p["score"] for p in mem)
            best = max(mem, key=lambda p: p["score"])
            name, col = TEAMS[t]
            out.append({"team": t, "name": name, "color": "#%02x%02x%02x" % col, "score": round(tot / len(mem)),
                        "total": tot, "n": len(mem), "mvp": best["name"], "mvp_score": best["score"]})
        return sorted(out, key=lambda r: (-r["score"], -r["total"]))

    def start(self, pool, rounds=None, secs=None, sets=None):
        with self.lock:
            if rounds: self.rounds = max(3, min(30, int(rounds)))
            if sets: self.sets = max(1, min(5, int(sets)))
            if secs: self.secs = max(8, min(60, int(secs)))
            qs = [q for q in pool if q.get("choices")]
            random.shuffle(qs)
            self.qs = []
            for q in qs[:self.rounds * self.sets]:
                ch = list(q["choices"]); right = ch[0]; random.shuffle(ch)
                self.qs.append({"cat": q.get("cat", ""), "q": q["q"], "choices": ch, "right": ch.index(right), "a": q.get("a", right),
                                "tune": q.get("tune"), "tune_ms": q.get("tune_ms", 30000)})
            for p in self.players.values():
                p.update(score=0, right=0)
            self.n, self.answers, self.last = 0, {}, {}
            self.state, self.t0 = "go", time.time()


    def next_round(self):
        with self.lock:
            if self.state == "break":
                self.state, self.t0, self.answers = "question", time.time(), {}

    def per(self):
        return max(1, min(self.rounds, len(self.qs)))

    def end(self):
        with self.lock:
            self.state = "off"

    # ---- players ----
    def join(self, name, pid=None):
        name = " ".join(str(name or "").split())[:14]
        if not name:
            raise ValueError("Type a name")
        with self.lock:
            if pid in self.players:
                self.players[pid]["name"] = name
                return pid
            for k, p in self.players.items():          # same name again (new phone, cleared page): same player
                if p["name"].lower() == name.lower():
                    return k
            pid = os.urandom(6).hex()
            self.players[pid] = {"name": name, "score": 0, "right": 0}
            if self.teams:                                # teams on: start them on the smallest team
                counts = [sum(1 for p in self.players.values() if p.get("team") == t) for t in range(self.teams)]
                self.players[pid]["team"] = counts.index(min(counts))
            return pid

    def answer(self, pid, choice):
        self.tick()
        with self.lock:
            if self.state != "question" or pid not in self.players:
                return False
            q = self.qs[self.n]
            if not (0 <= int(choice) < len(q["choices"])):
                return False
            old = self.answers.get(pid)
            if old and (old[2] >= 1 or old[0] == int(choice)):   # one change allowed, then it's final
                return False
            self.answers[pid] = (int(choice), time.time() - self.t0, 1 if old else 0)   # speed counts from the last tap
            return True

    # ---- the clock ----
    def tick(self):
        with self.lock:
            now = time.time()
            for _ in range(3):
                if self.state == "go" and now - self.t0 >= GAME_GO:
                    self.state, self.t0 = "question", self.t0 + GAME_GO
                elif self.state == "question" and now - self.t0 >= self.secs:   # always the full time: no early answers
                    self._score(min(now, self.t0 + self.secs))
                elif self.state == "reveal" and now - self.t0 >= GAME_REVEAL:
                    self.n += 1
                    if self.n >= len(self.qs):
                        self.state, self.t0 = "final", now
                    elif self.n % self.per() == 0:        # end of a round: scores for a bit
                        self.state, self.t0, self.answers = "break", self.t0 + GAME_REVEAL, {}
                    else:
                        self.state, self.t0, self.answers = "question", self.t0 + GAME_REVEAL, {}
                elif self.state == "break" and now - self.t0 >= GAME_BREAK:
                    self.state, self.t0, self.answers = "question", self.t0 + GAME_BREAK, {}
                else:
                    break

    def _score(self, at):
        q, self.last = self.qs[self.n], {}
        for pid, (c, took, _) in self.answers.items():
            pts = 0
            if c == q["right"]:
                pts = 100 + int(100 * max(0.0, 1 - took / self.secs))     # 100 for right, up to 100 more for fast
                self.players[pid]["score"] += pts
                self.players[pid]["right"] += 1
            self.last[pid] = pts
        self.state, self.t0 = "reveal", at

    def board(self):
        return sorted(({"name": p["name"], "score": p["score"], "right": p["right"], "pid": k} for k, p in self.players.items()),
                      key=lambda r: (-r["score"], -r["right"], r["name"].lower()))

    def view(self, pid=None):
        """What a phone needs to draw the game."""
        self.tick()
        with self.lock:
            now = time.time()
            per = self.per()
            out = {"state": self.state, "players": len(self.players), "rounds": self.rounds, "secs": self.secs,
                   "sets": self.sets, "set": min(self.n // per + 1, self.sets) if self.qs else 1,
                   "sets_total": max(1, -(-len(self.qs) // per)) if self.qs else self.sets,
                   "names": [p["name"] for p in self.players.values()][:40],
                   "teams_n": self.teams, "teams": self.team_board() if self.teams else [],
                   "team_names": [{"name": n, "color": "#%02x%02x%02x" % c,
                                   "n": sum(1 for p in self.players.values() if p.get("team") == i)} for i, (n, c) in enumerate(TEAMS[:self.teams])]}
            if self.state == "break":
                out["left"] = max(0, GAME_BREAK - (now - self.t0))
                out["done_set"] = self.n // per
            if self.state in ("go", "question", "reveal") and self.qs:
                q = self.qs[min(self.n, len(self.qs) - 1)]
                out.update(n=self.n % per + 1, total=per, cat=q["cat"], q=q["q"], choices=q["choices"],
                           answered=len(self.answers))
                if self.state == "go":
                    out.update(q="", choices=[], left=max(0, GAME_GO - (now - self.t0)))
                elif self.state == "question":
                    out["left"] = max(0.0, self.secs - (now - self.t0))
                else:
                    out.update(right=q["right"], answer=q["choices"][q["right"]],
                               got=sum(1 for v in self.last.values() if v))
            board = self.board()
            out["board"] = [{"name": r["name"], "score": r["score"]} for r in board[:15]]
            if pid in self.players:
                me = self.players[pid]
                mine_ = self.answers.get(pid)
                out["me"] = {"name": me["name"], "score": me["score"], "right": me["right"], "team": me.get("team"),
                             "rank": next(i for i, r in enumerate(board) if r["pid"] == pid) + 1,
                             "pick": mine_[0] if mine_ else None, "changed": bool(mine_ and mine_[2]),
                             "points": self.last.get(pid)}
            return out


GAME = TriviaGame()


# ---------------- the Top 10: what was sung here ----------------
PLAYS_FILE = os.path.join(HERE, "plays.json")       # every song played in the basement, for "Basement faves"


class Plays:
    """Counts songs that get played (for at least 40 s) so guests can see the basement's favorites and what's
    already been sung tonight."""

    def __init__(self):
        try:
            self.d = json.load(open(PLAYS_FILE))
        except (OSError, ValueError):
            self.d = {"songs": {}, "log": []}
        self.cur = None                                  # (id, started, who) of the song on now
        self.lock = threading.Lock()

    def save(self):
        try:
            tmp = PLAYS_FILE + ".tmp"
            json.dump(self.d, open(tmp, "w"))
            os.replace(tmp, PLAYS_FILE)
        except OSError:
            pass

    def seen(self, p, who):
        """Called whenever Spotify reports a song; counts it once it has played 40 s."""
        if not p:
            return
        with self.lock:
            if not self.cur or self.cur[0] != p["id"]:
                self.cur = [p["id"], time.time(), who, False]
            if not self.cur[3] and p["playing"] and p["pos"] >= 40:
                self.cur[3] = True
                song = self.d["songs"].setdefault(p["id"], {"track": p["track"], "artist": p["artist"], "n": 0})
                song["n"] += 1
                song["last"] = time.time()
                if who:
                    song["sung"] = song.get("sung", 0) + 1     # it was someone's karaoke request
                self.d["log"] = (self.d["log"] + [{"id": p["id"], "track": p["track"], "artist": p["artist"],
                                                   "who": who or "", "at": time.time()}])[-300:]
                if len(self.d["songs"]) > 3000:          # keep the file small: drop the one-offs
                    self.d["songs"] = {k: v for k, v in self.d["songs"].items() if v["n"] > 1}
                self.save()

    def hide(self, uri, on=True):
        """The owner takes a song off the Basement Top 10 (a wrong version, a joke pick). It keeps counting, just never listed."""
        k = str(uri or "")
        k = k[len("spotify:track:"):] if k.startswith("spotify:track:") else k   # karaoke PC songs are "pk:..." (a colon of their own)
        with self.lock:
            if k == "*":                                   # bring every hidden song back
                for v in self.d["songs"].values():
                    v.pop("hidden", None)
            elif k in self.d["songs"]:
                # the same song is often counted more than once (Spotify's copy, the karaoke PC's copy, another
                # release of it): take every copy off, or the next one just moves up into its place
                mine = self.d["songs"][k]
                for v in self.d["songs"].values():
                    if v is mine or self.copies(v, mine):
                        if on:
                            v["hidden"] = True
                        else:
                            v.pop("hidden", None)
            else:
                return False
            self.save()
            return True

    @staticmethod
    def same(v):
        """A song's name without the extras, to spot copies of it: 'Friends in Low Places - Remastered' by 'Garth Brooks; X'."""
        t = re.sub(r"[\(\[].*?[\)\]]|\s[-–]\s.*$|\bfeat\..*$|\bft\..*$", " ", str(v.get("track") or "").lower())
        a = re.split(r"[;,&]|\bfeat\b|\bft\b|\band\b", str(v.get("artist") or "").lower())[0]
        return re.sub(r"\W+", "", t) + "|" + re.sub(r"\W+", "", a)


    @classmethod
    def copies(cls, a, b):
        """True when two counted songs are the same song: same title, and the same first artist or one of them has no
        artist (the karaoke PC's copy of 'Sweet Caroline' often has none; Spotify's says Neil Diamond)."""
        ta, aa = cls.same(a).split("|")
        tb, ab = cls.same(b).split("|")
        if ta and ta == tb and (aa == ab or not aa or not ab):
            return True
        # the karaoke PC's file was named "Song - Artist", so its copy has the two the wrong way round:
        # "Morgan Wallen & Jelly Roll" by "Been By Now" is "Been By Now" by "Morgan Wallen"
        full = lambda v: re.sub(r"\W+", "", str(v.get("artist") or "").lower())
        swapped = lambda x, tx, y, ty, ay: bool(ay) and len(ty) >= 3 and full(x) == ty and (tx.startswith(ay) or ay.startswith(tx))
        return swapped(a, ta, b, tb, ab) or swapped(b, tb, a, ta, aa)

    def merged(self, count="n"):
        """Every song that isn't hidden, with its copies added together (Spotify's copy + the karaoke PC's copy + a
        remaster are one song to the people at the bar). Most played first. Call with the lock held."""
        out = []
        for k, v in sorted(self.d["songs"].items(), key=lambda kv: (not kv[1].get("artist"), -kv[1].get("n", 0))):
            if v.get("hidden"):
                continue
            m = next((x for x in out if self.copies(x, v)), None)
            if m:
                m["n"] += v.get("n", 0)
                m["sung"] += v.get("sung", 0)
                m["last"] = max(m["last"], v.get("last", 0))
            else:                                             # the copy with an artist comes first, so it names the row
                out.append({"key": k, "track": v["track"], "artist": v.get("artist", ""), "n": v.get("n", 0),
                            "sung": v.get("sung", 0), "last": v.get("last", 0)})
        return sorted(out, key=lambda x: (-x[count], -x["last"]))

    def faves(self, n=25):
        """The Top 10 / More faves: the songs picked the most climb the chart (Andrew, Dec 25: "if it's continued to
        be selected, move up the chart"); plays break ties, so songs nobody picked only fill in below."""
        with self.lock:
            m = sorted(self.merged(), key=lambda x: (-x["sung"], -x["n"], -x["last"]))
            return [{"uri": "spotify:track:" + x["key"], "track": x["track"], "artist": x["artist"], "n": x["n"], "sung": x["sung"]}
                    for x in m[:n]]

    def hits(self, n=75, least=30):
        """The basement's hits, for the karaoke PC's open mic ("Basement hits"): the songs played most here. A song
        counts when it has played at least twice or somebody asked for it; one-off songs (mostly the jukebox's own
        random picks) only fill the list up to `least` while there isn't much history yet. Most played first."""
        with self.lock:
            m = self.merged()
        real = [x for x in m if x["n"] >= 2 or x["sung"]]
        if len(real) < least:
            real += [x for x in m if x not in real][:least - len(real)]
        return [{"track": x["track"], "artist": x["artist"]} for x in real[:n]]

    def asked(self, n=25):
        """Songs guests have requested the most."""
        with self.lock:
            return [{"uri": "spotify:track:" + x["key"], "track": x["track"], "artist": x["artist"], "n": x["sung"]}
                    for x in self.merged("sung") if x["sung"]][:n]


    def tonight(self):
        with self.lock:
            since = time.time() - 8 * 3600
            return [{"uri": "spotify:track:" + e["id"], "track": e["track"], "artist": e["artist"], "who": e["who"],
                     "at": time.strftime("%I:%M", time.localtime(e["at"])).lstrip("0")}
                    for e in reversed(self.d["log"]) if e["at"] > since]


PLAYS = Plays()          # client id + refresh token (kept out of git)
REQUESTS_EACH = 2        # songs one person can have waiting in the queue


PK_NOISE = re.compile(r"[\(\[][^)\]]*(karaoke|instrumental|lyrics|backing|sing[- ]?along|in the style|originally|official)[^)\]]*[\)\]]", re.I)
PK_TRAIL = re.compile(r"\s*[-|:]?\s*(karaoke|instrumental)( version| track)?\s*$", re.I)


def pk_split(name):
    """'Journey - Don't Stop Believin' (Karaoke Version)' -> ("Don't Stop Believin'", 'Journey', whole name cleaned up)."""
    s = PK_NOISE.sub("", name or "")
    s = re.sub(r"\s+", " ", PK_TRAIL.sub("", s)).strip(" -|")
    parts = [x.strip() for x in re.split(r"\s+[-–—]\s+", s, maxsplit=1)]
    if len(parts) == 2 and all(parts):
        return parts[1], parts[0], s
    return s, "", s


# ---------------- where this is: at home, or a travelling player with an admin PIN ----------------
PLACE = {"at": 0.0, "name": "Basement", "traveller": False, "fixed": False}


def place():
    """Where this app is running. At home: "Basement". On a travelling player ("Karaoke Go"): its own name, its own
    Top 10 (plays.json here only ever holds what was sung on this PC) and an admin page behind a PIN. The player
    says which when it starts this program (--place); started without it (by hand, or by a player from before
    PC version 186), the player is asked, every minute."""
    if not PLACE["fixed"] and time.time() - PLACE["at"] > 60:
        PLACE["at"] = time.time()
        try:
            t = json.loads(PLAYER.call("/api/info", timeout=3) or b"{}").get("travel")
            if t:
                nm = re.sub(r"[-_ ]+", " ", str(t.get("name") or "")).strip().title()
                PLACE.update(name=nm or "Karaoke Go", traveller=True)
            else:
                PLACE.update(name="Basement", traveller=False)
        except Exception:
            PLACE["at"] = time.time() - 50                     # the player isn't answering yet: ask again in 10 s
    return PLACE


class Admin:
    """The admin page's PIN on a travelling player (Andrew, Dec 14: "an admin tab that I can log into with the
    password"). Guests get the song page; the phone app (volume, what plays when nobody sings, the PC's sound) opens
    only for a phone that gave the PIN, for 12 hours. Only a scrambled copy of the PIN is kept (here as the starting
    one Andrew chose, then in admin.json beside this file once he changes it). Forgotten: delete admin.json on that
    PC and the starting PIN is back. Five wrong tries from one phone: a minute's wait."""
    FILE = os.path.join(HERE, "admin.json")
    START = {"salt": "02fcba465b59719f", "hash": "da0722efc668e7a14163ef1b3b376f333a08c917103fa358681d5e1d0fdbcf02"}
    HOURS = 12

    def __init__(self):
        try:
            with open(self.FILE) as fh:
                self.d = json.load(fh)
        except (OSError, ValueError):
            self.d = {}
        self.bad = {}                                          # phone address -> [wrong tries, locked until]
        if not self.d.get("secret"):
            self.d["secret"] = os.urandom(16).hex()            # signs the "this phone is the admin" cookie
            self.save()

    def save(self):
        try:
            with open(self.FILE, "w") as fh:
                json.dump(self.d, fh)
        except OSError:
            pass

    @staticmethod
    def scramble(salt, pin):
        import hashlib
        return hashlib.sha256((salt + str(pin)).encode()).hexdigest()

    def check(self, pin, who=""):
        """True / False, or raises ValueError while this phone has to wait."""
        import hmac
        n, until = self.bad.get(who, [0, 0])
        if time.time() < until:
            raise ValueError("Too many wrong tries. Wait a minute and try again.")
        cur = self.d if self.d.get("hash") else self.START
        ok = hmac.compare_digest(self.scramble(cur["salt"], str(pin or "").strip()), cur["hash"])
        if ok:
            self.bad.pop(who, None)
        else:
            n += 1
            self.bad[who] = [0, time.time() + 60] if n >= 5 else [n, 0]
        return ok

    def change(self, new):
        new = str(new or "").strip()
        if not re.fullmatch(r"\d{4,8}", new):
            raise ValueError("The new PIN has to be 4 to 8 numbers")
        self.d["salt"] = os.urandom(8).hex()
        self.d["hash"] = self.scramble(self.d["salt"], new)
        self.d["secret"] = os.urandom(16).hex()                # every phone that was let in has to give the new PIN
        self.save()

    def _sig(self, exp):
        import hashlib, hmac
        return hmac.new(self.d["secret"].encode(), str(exp).encode(), hashlib.sha256).hexdigest()[:32]

    def token(self):
        exp = int(time.time()) + self.HOURS * 3600
        return "%d.%s" % (exp, self._sig(exp))

    def valid(self, token):
        import hmac
        try:
            exp, sig = str(token or "").split(".", 1)
            return int(exp) > time.time() and hmac.compare_digest(sig, self._sig(int(exp)))
        except ValueError:
            return False


ADMIN = None


def admin():
    global ADMIN
    if ADMIN is None:
        ADMIN = Admin()
    return ADMIN


def admin_gate():
    """Is the admin PIN in force here? Only on a travelling player."""
    return bool(place()["traveller"])


# ---------------- the player on this PC (barkaoke.py, port 5555) ----------------
class Player:
    FILE = os.path.join(HERE, "pikaraoke.json")          # the address and the words switch: kept between restarts and updates

    def __init__(self):
        try:
            with open(self.FILE) as fh:
                self.cfg = json.load(fh)
        except (OSError, ValueError):
            self.cfg = {}
        self.now, self.queue, self.up, self.err, self.note = None, [], False, "", ""
        self.seen_at = 0.0

    def active(self):
        """Is tonight's music karaoke (not Jukebox on the PC, not No music)?"""
        return MUSIC.get("mode") == "pikaraoke"

    def named(self):
        return "http://127.0.0.1:5555"                    # the player on this same PC


    def base(self):
        return "http://127.0.0.1:5555"


    def save(self):
        try:
            with open(self.FILE, "w") as fh:
                json.dump(self.cfg, fh)
        except OSError:
            pass

    def send(self, path, data, ctype, timeout=20):
        req = urllib.request.Request(self.base() + path, data=data, method="POST",
                                     headers={"User-Agent": "bar-karaoke-app", "content-type": ctype})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()

    def search(self, q, kind="video"):
        """Songs for a guest (or the owner): karaoke version or music video, songs already on the PC first."""
        j = json.loads(self.call("/api/search?kind=%s&q=%s" % ("video" if kind == "video" else "karaoke", urllib.parse.quote(q)), timeout=60) or b"{}")
        return self.rows(j)

    def alts(self, qid):
        """The owner tapped "wrong version" on a song in line: the other uploads of it, from the karaoke PC."""
        try:
            j = json.loads(self.call("/api/alts?id=" + urllib.parse.quote(str(qid or "")), timeout=75) or b"{}")
        except urllib.error.HTTPError as e:
            raise ValueError(json.loads(e.read() or b"{}").get("error") or "The karaoke PC said no")
        return {"song": j.get("song") or "", "kind": j.get("kind") or "", "alts": self.rows(j)}

    def rows(self, j):
        mmss = lambda d: "%d:%02d" % (d // 60, d % 60) if d else ""
        return [{"yt": r["yt"], "track": r.get("song") or r["title"], "title": r["title"], "artist": r.get("channel", ""),
                 "art": r.get("thumb", ""), "dur": mmss(int(r.get("dur") or 0)), "secs": int(r.get("dur") or 0),
                 "ready": bool(r.get("have")), "kind": r.get("kind"), "channel": r.get("channel", ""),
                 "ready_in": r.get("ready_in"), "score": r.get("score"), "words": r.get("words"), "other": bool(r.get("other")), "chosen": bool(r.get("chosen"))} for r in j.get("results", [])]

    def left(self, v):
        """A countdown from the PC (seconds when we last asked), counted down to now."""
        if v is None:
            return None
        return max(0, int(round(float(v) - (time.time() - (self.seen_at or time.time())))))

    def guest_line(self):
        """Who's up next, with the songs still downloading, for the guests' page."""
        return [{"who": str(q.get("user") or ""), "track": str(q.get("song") or q.get("title") or ""), "uri": "",
                 "id": q.get("id"), "getting": q.get("status") == "getting", "kind": q.get("kind"),
                 "ready_in": self.left(q.get("ready_in")), "starts_in": self.left(q.get("starts_in")),
                 "progress": q.get("progress") or 0, "words_in": self.left(q.get("words_in")), "failed": q.get("status") == "failed"}
                for q in self.queue if isinstance(q, dict)]

    def request(self, who, j):
        who = str(who or "").strip()[:30]
        if not who:
            raise ValueError("Put your name in first")
        mine = sum(1 for r in self.guest_line() if r["who"].lower() == who.lower())
        if mine >= REQUESTS_EACH:
            raise ValueError(f"You already have {mine} songs in line. Wait till one comes up.")
        if not j.get("yt"):
            raise ValueError("Pick a song")
        body = {"who": who, "yt": j["yt"], "title": str(j.get("title") or j.get("track") or "")[:160],
                "kind": "video" if j.get("kind") == "video" else "karaoke", "channel": j.get("channel", ""), "dur": int(j.get("secs") or 0)}
        try:
            self.send("/api/add", json.dumps(body).encode(), "application/json")
        except urllib.error.HTTPError as e:
            raise ValueError(json.loads(e.read() or b"{}").get("error") or "The karaoke PC said no")

    def unpick(self, who, qid):
        """A guest takes back a song they put in line themselves (the Bar Night page's ✕ Remove)."""
        who = str(who or "").strip().lower()
        e = next((q for q in self.queue if isinstance(q, dict) and q.get("id") and q.get("id") == qid), None)
        if not e:
            raise ValueError("That song isn't in line any more")
        if not who or str(e.get("user") or "").strip().lower() != who:
            raise ValueError("You can only take out your own songs")
        try:
            self.send("/api/control", json.dumps({"do": "remove", "id": qid}).encode(), "application/json", timeout=5)
        except urllib.error.HTTPError as err:
            raise ValueError(json.loads(err.read() or b"{}").get("error") or "The karaoke PC said no")
        self.poll(with_queue=True)


    def wf(self, q):
        """The word finder's port on this PC, asked on the phone's behalf: a phone can always reach this app, not always
        that port. (On a travelling player the player itself answers there, and asks home.) q = the request's own
        ?name=value pairs, values still as sent:
          words=<title>    the words and the report card of the song that is playing
          redo=<file>      "words were off": the song goes on the list and is done again
          reports=1        the list of reported songs;  mark=ok|off|drop&file=<file>  a person's word on one of them
          (nothing)        the report cards
        Raises when it doesn't answer within 20 s."""
        if q.get("redo"):
            path = "/redo?file=" + q["redo"] + "&from=" + urllib.parse.quote(place()["name"])
        elif q.get("words"):
            path = "/words?title=" + q["words"]
        elif q.get("mark") and q.get("file"):
            path = "/reports?mark=%s&file=%s" % (re.sub(r"\W", "", q["mark"]), q["file"])
        elif q.get("reports"):
            path = "/reports"
        else:
            path = "/status?grades=1"
        url = "http://127.0.0.1:%d%s" % (int(self.cfg.get("words_port", 5556)), path)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bar-karaoke-app"}), timeout=20) as r:
            return json.loads(r.read() or b"null")

    def ready_songs(self):
        """{"karaoke": {name: 1/0}, "video": {...}} from our player on the karaoke PC (asked at most once a minute)."""
        c = getattr(self, "_ready", None)
        if not c or time.time() - c[0] > 60:
            try:
                c = (time.time(), json.loads(self.call("/api/ready", timeout=5) or b"{}"))
            except Exception:
                c = (time.time() - 45, c[1] if c else {})     # the PC didn't answer: keep what we had, ask again soon
            self._ready = c
        return c[1]

    def call(self, path, post=False, timeout=3):
        req = urllib.request.Request(self.base() + path, data=b"" if post else None, method="POST" if post else "GET",
                                     headers={"User-Agent": "bar-karaoke-app"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()

    def push_hits(self):
        """Tell our player which songs get played most in the basement (its open mic has a "Basement hits" choice).
        In the background, at most every 10 minutes; a player too old to know about it just ignores the list."""
        if time.time() - getattr(self, "_hits_at", 0) < 600:
            return
        self._hits_at = time.time()

        def go():
            try:
                self.send("/api/open_mic", json.dumps({"hits": PLAYS.hits()}).encode(), "application/json", timeout=8)
            except Exception:
                self._hits_at = time.time() - 540                # didn't get through: again in a minute
        threading.Thread(target=go, daemon=True).start()

    def poll(self, with_queue=True):
        """Ask the player what's playing (and who's next). None = can't reach it."""
        try:
            n = json.loads(self.call("/now_playing?from=ticker", timeout=2.5) or b"null")   # (tells our player karaoke is the mode: its open mic waits for that)
            if not isinstance(n, dict):
                raise ValueError("still starting up")
            if with_queue:
                try:
                    q = json.loads(self.call("/get_queue", timeout=2.5) or b"[]")
                    self.queue = q if isinstance(q, list) else []
                except Exception:
                    pass
            self.now, self.up, self.err, self.seen_at = n, True, "", time.time()
            self.push_hits()
            return n
        except Exception as e:
            self.up = False
            self.err = "Can't reach the karaoke PC at " + self.base() + ". Is it on and the player running?"
            return None

    def status(self):
        n = self.now or {}
        return {"on": self.active(), "url": self.named(), "addr": self.base(), "up": self.up, "err": self.err if self.active() else "",
                "words": False, "note": self.note, "volume": round(float(self.cfg.get("vol", 0.8)) * 100),
                "app": "barkaoke",                                # (for a page opened before Jan 2027: it asked which player this is)
                "now": ({"title": n.get("now_playing"), "user": n.get("now_playing_user"), "pos": n.get("now_playing_position"),
                         "secs": n.get("now_playing_duration"), "paused": bool(n.get("is_paused")), "kind": n.get("kind") or "karaoke",
                         "alt_ready": bool(n.get("alt_ready")), "switching": bool(n.get("switching")), "id": n.get("id")} if n.get("now_playing") else None),
                "next_up": ({"title": n.get("up_next"), "user": n.get("next_user")} if n.get("up_next") and not n.get("now_playing") else None),
                "queue": [{"title": str(q.get("song") or q.get("title") or os.path.basename(str(q.get("file", "")))), "user": str(q.get("user", "")),
                           "id": q.get("id"), "kind": q.get("kind"), "status": q.get("status") or "ready", "progress": q.get("progress"),
                           "dur": q.get("dur"), "ready_in": self.left(q.get("ready_in")), "words_in": self.left(q.get("words_in")),
                           "starts_in": self.left(q.get("starts_in"))}
                          for q in self.queue if isinstance(q, dict)][:12]}

    def act(self, j):
        a = j.get("action")
        if a == "pk_fave_hide":                                          # owner: take a song off the Basement Top 10
            if not PLAYS.hide(j.get("uri"), j.get("on", True)):
                raise ValueError("That song isn't on the list")
        elif a == "pk_swap":                                            # "wrong version": this upload takes the song's place in line
            body = {"do": "swap", "id": j.get("id"), "yt": j.get("yt"), "title": str(j.get("title") or "")[:160],
                    "channel": str(j.get("channel") or "")[:80], "dur": int(j.get("secs") or 0)}
            try:
                self.send("/api/control", json.dumps(body).encode(), "application/json", timeout=10)
            except urllib.error.HTTPError as e:
                raise ValueError(json.loads(e.read() or b"{}").get("error") or "The karaoke PC said no")
            self.poll(with_queue=True)
        elif a in ("pk_switch", "pk_restart", "pk_remove", "pk_up"):    # our player: music video <-> karaoke, start over, the line
            do = {"pk_switch": "switch", "pk_restart": "restart", "pk_remove": "remove", "pk_up": "up"}[a]
            try:
                self.send("/api/control", json.dumps({"do": do, "id": j.get("id")}).encode(), "application/json", timeout=5)
            except urllib.error.HTTPError as e:
                raise ValueError(json.loads(e.read() or b"{}").get("error") or "The karaoke PC said no")
            self.poll(with_queue=True)
        elif a == "pk_skip":
            self.call("/skip", post=True)
        elif a == "pk_pause":
            self.call("/pause", post=True)
        elif a == "pk_vol":
            if "level" in j:                                            # slider: 0 to 100 %
                v = max(0.0, min(1.0, float(j.get("level", 0)) / 100.0))
                self.call("/volume/%.2f" % v, post=True)
            else:
                up = j.get("cmd") == "up"
                self.call("/vol_up" if up else "/vol_down", post=True)
                v = max(0.0, min(1.0, float(self.cfg.get("vol", 0.8)) + (0.1 if up else -0.1)))
            self.cfg["vol"] = round(v, 2)
            self.save()
        else:
            raise ValueError("Unknown karaoke button")


PLAYER = Player()


PC_VERSION_URL = "https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc/pc-version.txt"


def pc_update_ask():
    """The 🔄 Update button on the karaoke PC's own admin page (Andrew, Dec 31: "Add update button to admin tab"): what
    the Update Karaoke shortcut on its desktop does, from the phone. Looks up the newest version (from the exact
    commit GitHub's main is at: the plain address can be 5 minutes behind a push), and when the PC isn't on it, asks
    the PC to install it now. {"ok", "have", "latest", "same", "started", "error"}."""
    out = {"ok": False, "have": "", "latest": "", "same": False, "started": False, "error": ""}
    try:
        out["have"] = str(json.loads(PLAYER.call("/api/info", timeout=6) or b"{}").get("version") or "").strip()
    except Exception:
        return dict(out, error="The karaoke PC's player didn't answer")
    url = PC_VERSION_URL
    try:
        req = urllib.request.Request("https://api.github.com/repos/callis11/barkaoke/git/ref/heads/main", headers={"User-Agent": "bar-karaoke-app"})
        with urllib.request.urlopen(req, timeout=8) as r:
            sha = str((json.loads(r.read()).get("object") or {}).get("sha") or "")
        if re.fullmatch(r"[0-9a-f]{40}", sha):
            url = "https://raw.githubusercontent.com/callis11/barkaoke/%s/karaoke-pc/pc-version.txt" % sha
    except Exception:
        pass
    try:
        with urllib.request.urlopen(url + "?t=%d" % time.time(), timeout=8) as r:
            latest = r.read(32).decode("utf-8", "replace").strip()
        out["latest"] = latest if latest.isdigit() else ""
    except Exception:
        pass
    if out["latest"] and out["latest"] == out["have"]:
        return dict(out, ok=True, same=True)
    try:                                                   # not the newest, or the newest couldn't be looked up: ask anyway
        r = json.loads(PLAYER.send("/api/update_now", b"{}", "application/json", timeout=40) or b"{}")
        out.update(ok=bool(r.get("ok")), started=bool(r.get("started")), error=str(r.get("error") or "")[:160])
    except Exception as e:
        out["error"] = "The karaoke PC didn't take it: " + str(e)[:80]
    return out


def player_loop():
    """Follow the player on this PC: what's playing and who's in line (for the app and the guests' page). Each song
    somebody picked counts once for this place's Top 10 (both versions = one song; the open mic's own songs don't)."""
    tick = 0
    while True:
        try:
            if not PLAYER.active():
                PLAYER.note = ""
                time.sleep(2)
                continue
            n = PLAYER.poll(with_queue=(tick % 3 == 0))
            tick += 1
            name = (n or {}).get("now_playing")
            if n and name and n.get("now_playing_position") is not None and not n.get("open_mic"):
                try:
                    tr, ar, _ = pk_split(name)
                    PLAYS.seen({"id": "pk:" + re.sub(r"\W+", "", (tr + "|" + ar).lower()), "track": tr, "artist": ar,
                                "playing": not n.get("is_paused"), "pos": float(n["now_playing_position"])}, n.get("now_playing_user"))
                except Exception:
                    pass
            time.sleep(2.5 if n is not None else 3)
        except Exception as e:
            print("player loop:", e, file=sys.stderr)
            time.sleep(3)


# ---------------- tonight's music: Karaoke on the TV / Jukebox on the PC / No music ----------------
MUSIC_FILE = os.path.join(HERE, "standin-mode.json")      # (the name it has had since this was "the ticker's stand-in")
MUSIC = {"mode": "pikaraoke", "music_on": True}            # "pikaraoke" = karaoke on the TV, "jukebox" = Jukebox on the PC


def app_view():
    """What the phone app paints from: tonight's music choice and the player's state."""
    mode = MUSIC.get("mode")
    return {"on": False, "standin": True, "pikaraoke": PLAYER.status(),      # ("on", "standin", "juke_on", "follow": only a page left open since before PC version 186 reads them)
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


def music_keep():
    """Which music this PC is set to (Karaoke / Jukebox on the PC / No music), kept in a small file beside this one.
    The app is restarted by every PC update and starts as karaoke: without this, "No music" came undone by itself and
    the open mic started playing (Andrew, Dec 29). At home the player deletes the file when the ticker is back."""
    try:
        with open(MUSIC_FILE, "w") as fh:
            json.dump({"mode": MUSIC.get("mode"), "music_on": bool(MUSIC.get("music_on", True)), "at": time.time()}, fh)
    except OSError:
        pass


def music_load():
    try:
        with open(MUSIC_FILE) as fh:
            d = json.load(fh)
        # No age limit (there was one of 24 h until Dec 31): a choice older than a day was dropped at the next restart,
        # so "No music" turned back into karaoke and the open mic started in an empty basement at 1:45 am.
        if d.get("mode") in ("pikaraoke", "jukebox", "karaoke"):
            MUSIC["mode"], MUSIC["music_on"] = d["mode"], bool(d.get("music_on", True))
    except (OSError, ValueError, TypeError):
        pass


def music_forget():
    try:
        os.remove(MUSIC_FILE)
    except OSError:
        pass


def volume(what, step=0, level=None):
    """The volume control on the phone: this PC's own volume. step +1/-1 = 1 %, 0 = just read; level = 0-100.
    Returns {"what", "level" (None if unknown), "msg"}."""
    if what == "karaoke":
        # The karaoke PC's own (Windows) volume: it covers everything that PC plays (songs, open mic, its Spotify),
        # one knob instead of two (Andrew, Dec 14). The player's volume is set to 100% once and left there. A PC
        # whose sound controls don't answer falls back to the player's own volume.
        try:
            body = {"volume": max(0, min(100, int(round(float(level)))))} if level is not None else ({"step": 1 if step > 0 else -1} if step else {})
            raw = PLAYER.send("/api/audio", json.dumps(body).encode(), "application/json", timeout=8) if body \
                else PLAYER.call("/api/audio", timeout=6)
            au = json.loads(raw or b"{}")
            if au.get("ok") and au.get("volume") is not None:
                if not PLAYER.cfg.get("player_full"):
                    PLAYER.act({"action": "pk_vol", "level": 100})
                    PLAYER.cfg["player_full"] = True
                    PLAYER.save()
                return {"what": what, "level": int(au["volume"]), "msg": au.get("error") or "", "pc": True}
        except Exception:
            pass
        cur = round(float(PLAYER.cfg.get("vol", 0.8)) * 100)
        if level is None and step:
            level = cur + (1 if step > 0 else -1)
        if level is not None:
            level = max(0, min(100, int(round(float(level)))))
            PLAYER.act({"action": "pk_vol", "level": level})
            cur = level
        return {"what": what, "level": cur, "msg": ""}
    return {"what": what, "level": None, "msg": "Only this PC's own volume can be changed from here"}


# ---------------- the pages and their buttons ----------------
STATIC_FILES = {"icon-32.png": "image/png", "icon-180.png": "image/png", "icon-192.png": "image/png",
                "icon-512.png": "image/png", "manifest.json": "application/manifest+json",
                "play-32.png": "image/png", "play-180.png": "image/png", "play-192.png": "image/png", "play-512.png": "image/png",
                "play-manifest.json": "application/manifest+json",
                "ipad-manifest.json": "application/manifest+json", "ipad-play-manifest.json": "application/manifest+json"}

def make_handler():
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def is_admin(self):
            """Did this phone give the admin PIN (a travelling player's admin page)?"""
            m = re.search(r"(?:^|;\s*)adm=([\w.]+)", self.headers.get("Cookie") or "")
            return bool(m) and admin().valid(m.group(1))

        def page_body(self, page):
            """The pages say where they are: <body data-place="Karaoke Go">, with class="traveller" on a travelling player."""
            pl = place()
            tag = '<body%s data-place="%s">' % (' class="traveller"' if pl["traveller"] else "", html.escape(pl["name"], quote=True))
            return page.replace(b"<body>", tag.encode(), 1)

        def send(self, code, body, ctype="application/json", extra=None):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode()
            elif isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                if admin_gate() and not self.is_admin():        # a travelling player: the app is the admin page, PIN first
                    return self.send(302, b"", "text/plain", {"Location": "/play?admin=1"})
                page = open(os.path.join(HERE, "index.html"), "rb").read()
                page = self.page_body(page)
                self.send(200, page, "text/html; charset=utf-8")
            elif path.lstrip("/") in STATIC_FILES:                # icon + home-screen bookmark files
                name = path.lstrip("/")
                body = open(os.path.join(HERE, name), "rb").read()
                self.send(200, body, STATIC_FILES[name])
            elif path == "/remote":        # Karaoke Go: its PC remote, only past the admin PIN (the PC
                if admin_gate() and not self.is_admin():      # itself now refuses it from anyone but this app)
                    return self.send(302, b"", "text/plain", {"Location": "/play?admin=1"})
                try:
                    self.send(200, PLAYER.call("/remote", timeout=8), "text/html; charset=utf-8")
                except Exception as e:
                    self.send(502, ("The karaoke PC's remote didn't answer: %s" % e).encode(), "text/plain")
            elif path in ("/ipad", "/ipad-play"):         # old-iPad copies (iOS 12), made by tools/ipad/build.py
                if path == "/ipad" and admin_gate() and not self.is_admin():
                    return self.send(302, b"", "text/plain", {"Location": "/ipad-play?admin=1"})
                try:
                    page = open(os.path.join(HERE, path.lstrip("/") + ".html"), "rb").read()
                except OSError:
                    return self.send(404, b"The iPad pages aren't built yet (tools/ipad/build.py)", "text/plain")
                page = self.page_body(page)
                self.send(200, page, "text/html; charset=utf-8")
            elif path == "/play":                         # the trivia game page for everyone's phones
                page = open(os.path.join(HERE, "play.html"), "rb").read()
                page = self.page_body(page)
                self.send(200, page, "text/html; charset=utf-8")
            elif path == "/api/songs":                   # the guests' page: search for a song / see the line
                q = dict(kv.split("=", 1) for kv in self.path.split("?", 1)[1].split("&") if "=" in kv) if "?" in self.path else {}
                if q.get("ready"):                       # which songs are on the karaoke PC with their words checked
                    return self.send(200, PLAYER.ready_songs() if PLAYER.active() else {})
                if PLAYER.active():                   # Player is the music: requests go to it
                    if q.get("q"):
                        try:
                            return self.send(200, {"results": PLAYER.search(urllib.parse.unquote_plus(q["q"]), q.get("kind", "video")),
                                                   "pk": True, "app": "barkaoke"})
                        except Exception as e:
                            return self.send(400, {"error": str(e)})
                    n = (PLAYER.now or {}) if PLAYER.up else {}
                    return self.send(200, {"ok": PLAYER.up, "pk": True, "app": "barkaoke", "mode": "pikaraoke", "music_on": True,
                                           "requests": PLAYER.guest_line() if PLAYER.up else [],
                                           "now": {"track": n.get("now_playing"), "artist": "", "playing": not n.get("is_paused")} if n.get("now_playing") else None,
                                           "singer": n.get("now_playing_user") or None, "each": REQUESTS_EACH, "spq": [],
                                           "faves": PLAYS.faves(), "tonight": PLAYS.tonight(), "asked": PLAYS.asked()})
                juke = MUSIC.get("mode") == "jukebox" and MUSIC.get("music_on", True)    # Jukebox on the PC or No music: no line to join
                self.send(200, {"ok": False, "requests": [], "now": None, "singer": None, "each": REQUESTS_EACH, "spq": [],
                                "mode": "jukebox" if juke else "off", "music_on": bool(juke),
                                "off": ["The jukebox is playing tonight", "Karaoke is off right now. Ask the host to turn it on."] if juke
                                else ["The music is off right now", "Ask the host to turn karaoke on."]})
            elif path == "/api/wf":                       # the word finder, asked for the phone (see Player.wf)
                q = dict(kv.split("=", 1) for kv in self.path.split("?", 1)[1].split("&") if "=" in kv) if "?" in self.path else {}
                if (q.get("redo") or q.get("mark")) and admin_gate() and not self.is_admin():
                    return self.send(403, {"error": "Admin PIN needed", "admin": True})     # (a travelling player: these are the admin's)
                try:
                    self.send(200, PLAYER.wf(q))
                except Exception as e:
                    self.send(502, {"error": "the karaoke PC's word finder didn't answer: %s" % str(e)[:160]})
            elif path == "/api/karaoke":
                self.send(200, app_view())
            elif path == "/api/admin":                    # is there an admin PIN here, and has this phone given it?
                self.send(200, {"gate": admin_gate(), "in": admin_gate() and self.is_admin(), "place": place()["name"]})
            elif path == "/api/game":
                q = dict(kv.split("=", 1) for kv in self.path.split("?", 1)[1].split("&") if "=" in kv) if "?" in self.path else {}
                self.send(200, GAME.view(q.get("pid")))
            else:
                self.send(404, {"error": "not found"})

        def do_POST(self):
            path = self.path.split("?")[0]
            n = int(self.headers.get("Content-Length") or 0)
            q = dict(kv.split("=", 1) for kv in self.path.split("?", 1)[1].split("&") if "=" in kv) if "?" in self.path else {}
            if n > 2_000_000:
                return self.send(413, {"error": "too big"})
            body = self.rfile.read(n)
            if path == "/api/admin":                          # {"pin"} let this phone in / {"pin", "new"} change it / {"lock": true}
                try:
                    j = json.loads(body or b"{}")
                except ValueError:
                    j = {}
                if j.get("lock"):
                    return self.send(200, {"ok": True}, extra={"Set-Cookie": "adm=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"})
                try:
                    if not admin().check(j.get("pin"), self.client_address[0]):
                        return self.send(403, {"error": "That's not the PIN"})
                    if "new" in j:
                        admin().change(j.get("new"))
                except ValueError as e:
                    return self.send(429 if "wait" in str(e).lower() else 400, {"error": str(e)})
                return self.send(200, {"ok": True}, extra={"Set-Cookie": "adm=%s; Path=/; Max-Age=%d; HttpOnly; SameSite=Lax"
                                                                         % (admin().token(), Admin.HOURS * 3600)})
            if admin_gate() and not self.is_admin():          # a travelling player: guests pick songs and play trivia, the
                guest = path in ("/api/songs", "/api/pickem")  # rest (volume, the line, settings, the game's host buttons) is the admin's
                if path == "/api/game":
                    try:
                        guest = json.loads(body or b"{}").get("action") in ("join", "answer", "team")
                    except ValueError:
                        guest = False
                if not guest:
                    return self.send(403, {"error": "Admin PIN needed", "admin": True})
            if path == "/api/input":           # the PC remote's mouse / keys / typing (admin, see above)
                try:
                    return self.send(200, json.loads(PLAYER.send("/api/input", body or b"{}", "application/json", timeout=6) or b"{}"))
                except Exception as e:
                    return self.send(200, {"ok": False, "error": str(e)[:80]})
            try:
                if path == "/api/songs":                   # a guest's pick goes in the player's line, or comes back out
                    j = json.loads(body or b"{}")
                    try:
                        if not PLAYER.active():
                            raise ValueError("Karaoke is off right now. Ask the host to turn it on.")
                        if j.get("action") in ("skip", "remove", "next", "vote", "vote_skip"):
                            raise ValueError("That button is for the jukebox, and there is none on this PC.")
                        if j.get("action") == "unpick":      # a guest takes their own song back out of the line
                            PLAYER.unpick(j.get("who"), j.get("id"))
                        else:
                            PLAYER.request(j.get("who"), j)
                            PLAYER.poll(with_queue=True)
                        return self.send(200, {"ok": True, "pk": True, "requests": PLAYER.guest_line()})
                    except ValueError as e:
                        return self.send(400, {"error": str(e)})
                    except OSError as e:
                        return self.send(502, {"error": "Couldn't reach the karaoke PC: " + str(e)[:60]})
                elif path == "/api/karaoke":                 # load a song / go / pause / resume / nudge / stop
                    j = json.loads(body or b"{}")
                    if str(j.get("action", "")).startswith("pk_"):      # the player: skip, pause, the line, wrong version, volume
                        try:
                            if j.get("action") == "pk_alts":            # the other uploads of a song in line
                                return self.send(200, PLAYER.alts(j.get("id")))
                            PLAYER.act(j)
                        except ValueError as e:
                            return self.send(400, {"error": str(e)})
                        except Exception as e:
                            return self.send(502, {"error": "Couldn't reach the karaoke PC: " + str(e)[:80]})
                        return self.send(200, app_view())
                    if j.get("action") == "mode":                # 🎤 Karaoke on the TV / 💻 Jukebox on the PC / 🔇 No music
                        m = j.get("mode")
                        if m == "off":
                            MUSIC["music_on"] = False
                            if MUSIC.get("mode") == "pikaraoke":
                                MUSIC["mode"] = "karaoke"                     # (what "off" has always been saved as)
                        else:
                            MUSIC["mode"], MUSIC["music_on"] = ("jukebox" if m == "jukebox" else "pikaraoke"), True
                        music_keep()
                        return self.send(200, app_view())
                    if j.get("action") == "pc_out":                  # {"kind": "hdmi" | "jack"}: send the PC's sound that way
                        try:                                         # (the music tiles: TV on the game = out the jack)
                            au = json.loads(PLAYER.call("/api/audio", timeout=8) or b"{}")
                            dev = next((d for d in au.get("devices") or [] if d.get("kind") == j.get("kind") and d.get("plugged", True)), None)
                            if dev and not dev.get("on"):
                                au = json.loads(PLAYER.send("/api/audio", json.dumps({"device": dev["id"]}).encode(), "application/json", timeout=10) or b"{}")
                        except Exception as e:
                            au = {"ok": False, "error": str(e)[:80]}
                        v = app_view(); v["audio"] = au
                        return self.send(200, v)
                    if j.get("action") == "pc_audio":                # the karaoke PC's own sound: which output, how loud, its sound tune
                        try:
                            body2 = {k: j[k] for k in ("device", "volume", "step", "mute", "eq") if k in j}   # eq: the sound tune (PC 124+)
                            raw = PLAYER.send("/api/audio", json.dumps(body2).encode(), "application/json", timeout=10) \
                                if body2 else PLAYER.call("/api/audio", timeout=8)
                            au = json.loads(raw or b"{}")
                        except Exception as e:
                            au = {"ok": False, "error": "This PC's player is too old for this (it needs version 120): " + str(e)[:60], "devices": []}
                        v = app_view(); v["audio"] = au
                        return self.send(200, v)
                    if j.get("action") == "pc_info":                 # the karaoke PC's /api/info (Karaoke Go's health line)
                        try:
                            return self.send(200, {"info": json.loads(PLAYER.call("/api/info", timeout=6) or b"{}")})
                        except Exception as e:
                            return self.send(200, {"info": {}, "error": str(e)[:80]})
                    if j.get("action") == "pc_update":               # the 🔄 Update button: install the PC's newest version now
                        return self.send(200, {"update": pc_update_ask()})
                    if j.get("action") == "pc_quiet":                # music off: the karaoke PC's open mic stops now (PC 151+)
                        try:
                            raw = PLAYER.send("/api/quiet", b"{}", "application/json", timeout=10)
                            return self.send(200, json.loads(raw or b"{}"))
                        except Exception as e:
                            return self.send(200, {"ok": False, "error": str(e)[:80]})
                    if j.get("action") == "pc_jukebox":              # jukebox on the karaoke PC: open mic off + Spotify in front / TV page back (PC 132+)
                        try:
                            raw = PLAYER.send("/api/jukebox", json.dumps({"on": bool(j.get("on"))}).encode(), "application/json", timeout=30)
                            return self.send(200, json.loads(raw or b"{}"))
                        except Exception as e:
                            return self.send(200, {"ok": False, "error": str(e)[:80]})
                    if j.get("action") == "pc_mouse":                # the phone as the karaoke PC's mouse, while the game window is big (PC 127+)
                        try:
                            body2 = {k: j[k] for k in ("dx", "dy", "click", "scroll", "key") if k in j}
                            raw = PLAYER.send("/api/corner/input", json.dumps(body2).encode(), "application/json", timeout=4)
                            return self.send(200, json.loads(raw or b"{}"))
                        except Exception as e:
                            return self.send(200, {"ok": False, "error": str(e)[:80]})
                    if j.get("action") == "pc_wifi":                 # Karaoke Go's Wi-Fi: look, scan, join (barkaoke 142+; admin PIN on a traveller)
                        try:
                            body2 = {k: j[k] for k in ("join", "password", "scan") if k in j}
                            raw = PLAYER.send("/api/wifi", json.dumps(body2).encode(), "application/json", timeout=25)
                            return self.send(200, json.loads(raw or b"{}"))
                        except Exception as e:
                            msg = str(e)
                            if "404" in msg:
                                msg = "Karaoke Go needs its update for this (version 142)"
                            return self.send(200, {"ok": False, "error": msg[:120]})
                    if j.get("action") == "pc_corner":               # the game in a corner of the karaoke PC's screen (PC 126+)
                        try:
                            body2 = {k: j[k] for k in ("on", "site", "url", "spot", "size", "sound", "big", "fav_add", "fav_del") if k in j}
                            raw = PLAYER.send("/api/corner", json.dumps(body2).encode(), "application/json", timeout=30) \
                                if body2 else PLAYER.call("/api/corner", timeout=8)
                            co = json.loads(raw or b"{}")
                        except Exception as e:
                            msg = str(e)
                            if isinstance(e, urllib.error.HTTPError) and e.code == 400:   # the PC said no to a link or a name: its own words
                                try:
                                    msg = json.loads(e.read() or b"{}").get("error") or msg
                                except Exception:
                                    pass
                            elif "404" in msg:
                                msg = "The karaoke PC needs its update for this (version 129)"
                            co = {"ok": False, "error": msg[:120]}
                            try:                                     # (keep the card painted: what it's set to now)
                                cur = json.loads(PLAYER.call("/api/corner", timeout=6) or b"{}")
                                if cur.get("ok"):
                                    co = dict(cur, msg=msg[:120])
                            except Exception:
                                pass
                        v = app_view(); v["corner"] = co
                        return self.send(200, v)
                    if j.get("action") == "om":                      # the karaoke PC's open mic: on/off and genres
                        try:
                            body = {k: j[k] for k in ("on", "genres", "trivia_video") if k in j}
                            body["hits"] = PLAYS.hits()              # the basement's most played, for "Basement hits"
                            raw = PLAYER.send("/api/open_mic", json.dumps(body).encode(), "application/json", timeout=8)
                            om = json.loads(raw or b"{}")
                        except Exception as e:
                            om = {"err": "The karaoke PC didn't answer (it needs version 114 or newer): " + str(e)[:60]}
                        v = app_view(); v["om"] = om
                        return self.send(200, v)
                    if j.get("action") == "vol":                     # the one volume control on the Music tab
                        w = j.get("what") or "karaoke"
                        try:
                            res = volume(w if w in ("karaoke", "spotify", "tv") else "karaoke", int(j.get("step") or 0),
                                         j.get("level"))
                        except Exception as e:
                            res = {"what": w, "level": None, "msg": "Couldn't change it: " + str(e)[:80]}
                        v = app_view(); v["vol"] = res
                        return self.send(200, v)
                    return self.send(400, {"error": "Unknown karaoke button"})
                elif path == "/api/game":                    # players: join / answer.  host: open / start / end
                    j = json.loads(body or b"{}")
                    act = j.get("action")
                    if act == "join":
                        try:
                            return self.send(200, {"pid": GAME.join(j.get("name"), j.get("pid"))})
                        except ValueError as e:
                            return self.send(400, {"error": str(e)})
                    if act == "answer":
                        return self.send(200, {"ok": GAME.answer(j.get("pid"), j.get("choice", -1))})
                    if act == "team":                        # a player picks their team
                        GAME.pick_team(j.get("pid"), j.get("team", 0))
                        return self.send(200, GAME.view(j.get("pid")))
                    if act == "teams":                       # host: solo or 2-4 teams
                        GAME.set_teams(j.get("n", 0))
                        return self.send(200, GAME.view())
                    if act == "open":
                        GAME.open()
                    elif act == "start":
                        need = max(3, min(30, int(j.get("rounds") or 10))) * max(1, min(5, int(j.get("sets") or 1)))
                        GAME.start(game_pool(j.get("kinds"), j.get("level", "mix"), bool(j.get("kids")), need),
                                   j.get("rounds"), j.get("secs"), j.get("sets"))
                    elif act == "next":
                        GAME.next_round()
                    elif act == "clear":
                        GAME.clear_players()
                    elif act == "end":
                        GAME.end()
                    return self.send(200, GAME.view())
                else:
                    return self.send(404, {"error": "not found"})
            except Exception as e:
                return self.send(400, {"error": str(e)})
            self.send(404, {"error": "not found"})
    return H

def start_web(port):
    srv = ThreadingHTTPServer(("0.0.0.0", port), make_handler())
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"control page on port {port}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, help="the port the phone app and the guests' page are served on (default 8080)")
    ap.add_argument("--place", help='where this PC is, from the player: "home", or "travel:<name>" on a travelling player (its admin PIN is on)')
    ap.add_argument("--standin", action="store_true", help="(ignored: a player from before PC version 186 starts this program with it)")
    args = ap.parse_args()
    if args.place:
        t = args.place.startswith("travel")
        nm = re.sub(r"[-_ ]+", " ", args.place.partition(":")[2]).strip().title()
        PLACE.update(fixed=True, traveller=t, name=(nm or "Karaoke Go") if t else "Basement")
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
