#!/usr/bin/env python3
"""Bar Karaoke: the karaoke PC's own player (replaces PiKaraoke). Our code, run from the ticker app.

- Search YouTube for a song as a KARAOKE version or the real MUSIC VIDEO (yt-dlp), ranked so real karaoke channels /
  official videos come first; songs already on the PC come first of all.
- Download (yt-dlp, 720p mp4 so the PC plays it smoothly), keep the line, and play it full screen on the TV
  (tv.html in a kiosk browser). Between songs the TV shows who's up next.
- Every song can be switched between its karaoke version and its music video; the other version is fetched in the
  background so the switch is quick, and it picks up at the same spot.
- Talks the same language as PiKaraoke (/now_playing, /get_queue, /skip, /pause, /volume...) so the ticker and the
  word finder keep working, plus its own /api/... for search, adding songs and switching versions.

Runs on the karaoke PC: python barkaoke.py   (settings in barkaoke.json next to it: port, songs folder, tools)
"""
import json
import random
import hashlib
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import http.client
import urllib.parse
import urllib.request

HIDE = 0x08000000 if os.name == "nt" else 0          # CREATE_NO_WINDOW: yt-dlp / ffmpeg never pop a black window on the TV
if os.name == "nt":                                   # ...and so that no call can ever forget it: every program started from
    _popen_init = subprocess.Popen.__init__           # here gets no window (this player runs under pythonw on the TV's desktop)

    def _popen_no_window(self, *a, **kw):
        kw["creationflags"] = kw.get("creationflags", 0) | HIDE
        _popen_init(self, *a, **kw)
    subprocess.Popen.__init__ = _popen_no_window
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
try:                                                  # which exact barkaoke.py this is (the first 10 of its sha1; compare: sha1sum
    import hashlib                                    # karaoke-pc/barkaoke.py). The version number alone can lie: on Dec 15, 2026
    with open(os.path.abspath(__file__), "rb") as _f:     # GitHub handed the PC a 5-minute-old file under a new number.
        CODE_ID = hashlib.sha1(_f.read()).hexdigest()[:10]
except Exception:
    CODE_ID = ""
CFG = {
    "port": 5555,                                              # same port PiKaraoke used: the ticker already points here
    "songs": os.path.join(os.path.expanduser("~"), "karaoke-songs"),
    "ytdlp": "", "ffmpeg": "", "browser": "",
    "open_tv": True,                                           # open the TV screen in a full-screen browser at start
    "intro_secs": 8,
    "fix_first": True,                                         # a sing-along with failing words is fixed before it plays, like a new song
    "fix_wait": 900,                                           # ...but it's held this long at most (a safety net only)
    "words_wait": 900,                                         # Andrew, Dec 24: a song never starts before its words are done.
                                                               # 15 min is only a safety net; a word finder that stops answering
                                                               # lets the song go at once (words_pending)                                         # up to this long on the "up next" card while the words get lined up                                           # the "up next" card between songs
    "height": 720,                                             # video size to download (the PC plays 720p smoothly)
    "open_mic": True,                                          # nobody in line: play sing-alongs, words on, anyone can grab a mic
    "open_mic_after": 45,                                      # ...this many seconds after the last singer's song ends
}
try:
    with open(os.path.join(HERE, "barkaoke.json"), encoding="utf-8") as f:
        CFG.update(json.load(f))
except Exception:
    pass


try:                                                           # a travelling player has travel.json one folder up:
    with open(os.path.join(os.path.dirname(HERE), "travel.json"), encoding="utf-8-sig") as f:   # see "a travelling player" below
        CFG.update({k: v for k, v in json.load(f).items() if k in ("home", "songs", "keep_gb", "name")})
except Exception:
    pass
HOME = str(CFG.get("home") or "").rstrip("/")                  # the karaoke PC at home, e.g. http://karaoke:5555 ("" = this IS a home PC)
WF_URL = str(CFG.get("wf") or "http://127.0.0.1:5556").rstrip("/")   # the word finder on this PC
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # straight there, never through a proxy set in Windows


def tool(name, extra=()):
    if CFG.get(name):
        return CFG[name]
    for c in extra:
        if c and os.path.exists(c):
            return c
    return shutil.which(name) or name


BIN = r"C:\ProgramData\karaoke\bin"
YTDLP = tool("ytdlp", [os.path.join(BIN, "yt-dlp.exe")]) if os.name == "nt" else tool("ytdlp", [shutil.which("yt-dlp") or ""])
FFMPEG = tool("ffmpeg")
os.environ["PATH"] = BIN + os.pathsep + os.path.dirname(FFMPEG) + os.pathsep + os.environ.get("PATH", "")
# ---- a travelling player keeps its songs on its second drive (Karaoke Go, Dec 16 2026) ----
# Andrew: Karaoke Go's C: drive is only 56 GB and was under 20 GB free with song copies; "change this karaoke go to
# copy to the D drive now and not the C drive so we leave the C drive just for processing". On a traveller (travel.json
# has "home") with a D: (or another) drive of 30 GB+ and no "songs" of its own in travel.json: the songs folder is
# <drive>:\karaoke-songs. The first start moves what is on C: over (robocopy /MOVE; the songs are only copies, home
# has every original) and fixes the file paths in library.json. Notes in SONGS_MOVE (shown in /api/info as
# "songs_move"). If that drive is missing at a later start (card pulled out), C: is used and the songs come again
# from home as they are picked.
SONGS_MOVE = {}


def songs_drive():
    """The drive for a traveller's songs: the first fixed / removable drive other than C: with 30 GB or more."""
    if os.name != "nt":
        return None
    import ctypes
    for letter in "DEFGH":
        root = letter + ":\\"
        try:
            kind = ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(root))
            if kind not in (2, 3):                             # removable (an SD card) or fixed
                continue
            if shutil.disk_usage(root).total >= 30e9:
                return root
        except Exception:
            continue
    return None


def songs_to_drive():
    old = CFG["songs"]
    if not str(CFG.get("home") or "") or os.name != "nt":
        return
    try:
        with open(os.path.join(os.path.dirname(HERE), "travel.json"), encoding="utf-8-sig") as f:
            if json.load(f).get("songs"):
                return                                         # (a songs folder was set by hand: leave it)
    except Exception:
        pass
    root = songs_drive()
    if not root:
        SONGS_MOVE["note"] = "no second drive of 30 GB or more: songs stay on C:"
        return
    new = os.path.join(root, "karaoke-songs")
    CFG["songs"] = new
    SONGS_MOVE.clear()
    SONGS_MOVE.update(drive=root, folder=new)
    if os.path.normcase(os.path.abspath(old)) == os.path.normcase(os.path.abspath(new)) or not os.path.isdir(old):
        return
    if not any(os.scandir(old)):
        return
    size = sum(os.path.getsize(os.path.join(dp, fn)) for dp, _, fns in os.walk(old) for fn in fns)
    free = shutil.disk_usage(root).free
    if size + 3e9 > free:
        SONGS_MOVE["note"] = "not enough room on %s for the songs on C: (%.1f GB): new songs go there, old ones stay" % (root, size / 1e9)
        CFG["songs"] = old
        return
    os.makedirs(new, exist_ok=True)
    t0 = time.time()
    r = subprocess.run(["robocopy", old, new, "/E", "/MOVE", "/R:1", "/W:1", "/NFL", "/NDL", "/NP", "/NJH", "/NJS"],
                       capture_output=True, text=True, timeout=6 * 3600)
    SONGS_MOVE.update(moved_gb=round(size / 1e9, 1), secs=int(time.time() - t0), robocopy=r.returncode)
    if r.returncode >= 8:                                      # robocopy: 8 and up = something failed
        SONGS_MOVE["note"] = "the move stopped part way (robocopy %d): the rest moves at the next start" % r.returncode
    # library.json and its spare listed the old place: point them at the new one
    for name in ("library.json", "library.bak.json"):
        path = os.path.join(new, name)
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                lib = json.load(f)
            items = lib.values() if isinstance(lib, dict) else lib
            n = 0
            for e in items:
                fp = e.get("file") if isinstance(e, dict) else None
                if fp and os.path.normcase(fp).startswith(os.path.normcase(old)):
                    e["file"] = new + fp[len(old):]
                    n += 1
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(lib, f)
            os.replace(path + ".tmp", path)
            SONGS_MOVE[name] = n
        except Exception as e:
            SONGS_MOVE[name] = "not fixed: " + str(e)[:80]


try:
    songs_to_drive()
except Exception as _e:
    SONGS_MOVE["error"] = str(_e)[:160]
os.makedirs(CFG["songs"], exist_ok=True)
LIB_FILE = os.path.join(CFG["songs"], "library.json")


for _s in (sys.stdout, sys.stderr):                 # the log file is opened in Windows' own encoding, which has no emoji:
    try:                                             # a title like "\U0001f3a4 Karaoke ..." must print as "?", not raise
        _s.reconfigure(errors="replace")
    except Exception:
        pass


def log(*a):
    """Never raises. (Dec 11: an emoji in a song title raised here inside the download loop's own error handler and
    killed the background download thread for the night.)"""
    try:
        print(time.strftime("%H:%M:%S"), *a, file=sys.stderr, flush=True)
    except Exception:
        try:
            print(time.strftime("%H:%M:%S"), *(str(x).encode("ascii", "replace").decode() for x in a), file=sys.stderr, flush=True)
        except Exception:
            pass


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", (s or "").lower())).strip()


NOISE = re.compile(r"[\(\[][^)\]]*(karaoke|instrumental|lyrics?|official|video|audio|hd|4k|remaster\w*|version|with vocals|sing ?along|backing track|in the style of)[^)\]]*[\)\]]", re.I)


def song_name(title):
    """'Journey - Don't Stop Believin' (Official Karaoke Version) | Sing King' -> "Journey - Don't Stop Believin'"."""
    words = lambda t: re.sub(r"\s+", " ", re.sub(r"\b(karaoke|official music video|official video|lyric video|lyrics)\b", "", t, flags=re.I)).strip(" -–—|:")
    for part in re.split(r"\s+[|│]\s+", NOISE.sub("", title or "")):
        if words(part):                                       # "Karaoke | Pour Me A Drink ...": the first part that says
            return words(part)                                # anything (it used to come out as "", see have_song)
    return ""


KARAOKE_CHANNELS = ("sing king", "karafun", "stingray karaoke", "the karaoke channel", "karaoke version", "party tyme",
                    "cc karaoke", "zzang karaoke", "karaokey", "sunfly", "musisi karaoke", "karaoke hits", "singsong")


# Which video a sing along uses, best first (Andrew's order):
#   1. the artist's VEVO upload   2. the official video on the artist's or label's own channel   3. their official
#   audio / album upload   4. a concert / live / TV performance   5. an acoustic version   6. a cover (a different
#   singer, and the hardest to line the words up with)
# ...unless the search itself says "cover", "live"/"concert" or "acoustic": then that kind comes first.
# NEVER: "unofficial" and fan videos, dance and drone videos, kids' channels, remixes and sped-up takes.
# Only 1 and 2 are ever fetched ahead of time.
NEVER_RECORD = re.compile(
    r"unofficial|fan[- ]?made|\btribute\b|\breaction\b|\bdance (video|version|cover|practice|challenge|tutorial|choreo\w*)\b|\bchoreograph\w*|\bdrone\b|\bkids? songs?\b|\bfor kids\b|\bkidz\b"
    r"|\b(8d|slowed|sped up|nightcore|remix|mashup|instrumental|tutorial)\b", re.I)
COVER = re.compile(r"[\(\[][^)\]]*\bcover\b|\bcover (by|version|song)\b|\bcover\s*$|\bcovers?\s*[-|]|\bcovered by\b", re.I)
LIVE_TAKE = re.compile(
    r"live\s*@|[\(\[]\s*live\b|\blive\s*[\)\]]|\blive (at|from|in|on|version|performance)\b|-\s*live\s*$|\bperformance\b|\bsessions?\b"
    r"|\b(stadium|arena|amphitheat\w+|concert|festival|finale|tour)\b|tiny desk|opry"
    r"|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\.? \d{1,2},? ?(19|20)\d\d|\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b", re.I)
ACOUSTIC = re.compile(r"\bacoustic\b|\bunplugged\b|\bstripped\b", re.I)
ASKS = {"acoustic": ("acoustic", "unplugged", "stripped"), "live": ("live", "concert"), "cover": ("cover",)}


ODD_KARAOKE = re.compile(r"\b(ukulele|piano|acoustic|unplugged|stripped|guitar only|acoustic guitar|slow(?:ed)? version|lower key|higher key|key of [a-g]\b"
                         r"|[+-]\d ?(?:key|semitones?)|melody|guide melody|instrumental only|music box|lullaby|8.?bit|nightcore|sped up|reverb)\b", re.I)


# Somebody else singing the song: TV talent shows and "<person> sings "Song" by <the artist>" uploads. These slip past
# the cover check (nobody writes "cover" on them) and past the live check's low score when nothing else is on the PC.
SOMEONE_ELSE = re.compile(
    r"\bthe voice\b\s*(\||:|-|top|season|\d|uk|australia|kids|usa|blind|battles?|knockouts?|finale|live|playoffs?)|american idol|got talent"
    r"|\bx factor\b|\bagt\b|\bbgt\b|blind auditions?|\bauditions?\b|\bknockouts?\b|battle rounds?"
    r"|\btop \d{1,2}\b\s*\||\|\s*(nbc|abc|cbs|fox|itv)\b|has everyone on their feet|\bcontestant\b|\bcoach(es)?\b"
    r"|\b(sings|covers)\s+[\"“‘']|[\"“”'‘’][^\"“”]{2,60}[\"“”'‘’]\s+by\s+\w", re.I)
SHOW_CHANNELS = ("the voice", "american idol", "got talent", "talent recap", "x factor", "nbc", "abc")


def someone_else(title, channel=""):
    """True when this upload is another person singing the song (a talent show, a "Song" by Artist performance)."""
    ch = (channel or "").strip().lower()
    if ch.endswith("vevo") or ch.endswith(" - topic"):        # the label's own upload is the record, whatever the title says
        return False
    return bool(SOMEONE_ELSE.search(title or "")) or ch in SHOW_CHANNELS


def other_take(title):
    """"acoustic" / "live" / "cover" / "" for a title (the first that fits)."""
    t = title or ""
    return "acoustic" if ACOUSTIC.search(t) else "live" if LIVE_TAKE.search(t) else "cover" if COVER.search(t) else ""


def never(title, q=""):
    """A fan video, remix, tutorial...: never the record. Unless the word that says so is in the song that was asked
    for ("Ignition (Remix)", "Tribute")."""
    asked = set(norm(q).split())
    for m in NEVER_RECORD.finditer(title or ""):
        w = norm(m.group(0)).split()
        if not w or not all(x in asked for x in w):
            return True
    return False


def not_the_record(title):
    """Not the record at all, or another take of it (cover, concert, acoustic)."""
    return bool(NEVER_RECORD.search(title or "")) or bool(other_take(title))


# record labels that post their artists' real videos under the label's own name ("RHINO" has The B-52's - Love Shack)
LABELS = re.compile(r"^\s*(rhino|atlantic|warner|sony|universal|umg|capitol|interscope|columbia|republic|big machine|island|rca|"
                    r"epic|def jam|motown|geffen|polydor|parlophone|emi|elektra|mercury|arista|bmg|legacy|big loud|broken bow|"
                    r"curb|mca|sub pop|roadrunner|fueled by ramen|hollywood)"
                    r"(\s+(records?|music|recordings|nashville|entertainment|group|label group|music group))*\s*$")   # the whole name, not a word in it
OWN_TAILS = ("music", "tv", "band", "channel", "hq", "online", "videos", "video", "live", "vevo", "official", "theband", "musicvideos")


def trusted_channel(title, channel, q=""):
    """The artist's own channel, their label, VEVO, or YouTube's album upload ("Topic"). The artist's own channel
    is one whose name is in the video's title or in what was searched for ("Burn It Down (Radio Edit)" on the
    channel "Parker McCollum", found by searching "parker mccollum burn it down")."""
    t, ch = (title or "").lower(), (channel or "").lower()
    if not ch:
        return False
    own = norm(ch.replace("vevo", "")).replace(" ", "").replace("'", "")
    flat = lambda x: norm(x).replace(" ", "").replace("'", "")
    if ch.endswith(" - topic") or ch.endswith("vevo") or "official" in ch or "records" in ch or LABELS.search(ch):
        return True
    if len(own) >= 3 and (own in flat(t) or own in flat(q)):
        return True
    # "TheKillersMusic", "ColdplayTV", "Bryan Adams Music": the artist's name with a word stuck on (the artist is what
    # the title says before " - "). Not a fan, lyrics, tribute, cover or karaoke channel with the name in it.
    artist = flat(re.split(r"\s+[-–—]\s+", t)[0]) if re.search(r"\s[-–—]\s", t) else ""
    return bool(len(artist) >= 4 and own.startswith(artist) and own[len(artist):] in OWN_TAILS)


def rank(r, kind, q=""):
    t, ch = (r.get("title") or "").lower(), (r.get("channel") or "").lower()
    sc = 0.0
    if kind == "karaoke":                                       # the music, the words, the singer carries it
        sc += 4 if any(k in ch for k in KARAOKE_CHANNELS) else 0
        sc += 2 if "karaoke" in t else -3
        sc -= 2 if re.search(r"\b(with lyrics|lyric video|cover|live|reaction|tutorial|duet with me|male key|female key)\b", t) else 0
        sc -= 3 if re.search(r"\b(with (lead )?vocals?|lead vocal|full vocals?|original vocals?)\b", t) else 0   # light backing vocals are fine
        odd = ODD_KARAOKE.findall(t)                            # not the record's own sound: only when that's what was asked for
        sc -= 6 if odd and not any(w in norm(q).split() for o in odd for w in norm(o).split()) else 0
    else:                                                       # sing along: the real song; our words go on top
        topic = ch.endswith(" - topic")                         # YouTube's album-cover upload of the record
        trusted = trusted_channel(t, ch, q) or "music" == ch[-5:] and norm(ch[:-5]) in norm(t)
        take, asked = other_take(t), norm(q).split()
        if never(t, q):
            sc = -10.0                                          # fan video, dance video, remix...: never
        elif someone_else(t, ch):                               # a talent show, somebody else singing it: last of all,
            sc = 13.0 if "cover" in asked[-2:] else 0.5         # unless a cover is what was asked for
        elif take:                                              # concert 3, acoustic 2, cover 1; first when asked for
            said = asked if take == "acoustic" else asked[-2:]   # "... live" at the end asks for it; "Live Like You Were Dying" doesn't
            sc = 13.0 if any(w in said for w in ASKS[take]) else {"live": 3.0, "acoustic": 2.0, "cover": 1.0}[take]
            sc += 0.5 if trusted else 0
        elif ch.endswith("vevo"):
            sc = 12.0                                           # 1. VEVO
        elif trusted:                                           # 2. the artist's or label's own channel
            sc = 7.0 if topic or re.search(r"official (audio|visuali[sz]er)|\baudio\b|visuali[sz]er", t) else 9.0
        else:                                                   # a stranger's upload ("official video" is easy to type)
            sc = 5.0 if "official" in t and "video" in t else 4.0
            words = re.sub(r"[\(\[].*?[\)\]]", " ", t).split()
            sc -= 4 if len(words) > 9 else 0                   # "Song - Artist A heartfelt and introspective song"
        if sc > 0:
            sc -= 6 if "karaoke" in t else 0
            sc -= 4 if re.search(r"\b(lyrics?|lyric video)\b", t) else 0   # words already on it: ours would double up
    d = r.get("duration") or 0
    sc -= 3 if d and (d < 90 or d > 600) else 0                  # shorts and hour-long mixes
    return sc


def pc_version():
    """The update number this PC is on (apply.ps1 saves it next to the player)."""
    try:
        with open(os.path.join(HERE, "version.txt"), encoding="utf-8-sig") as f:
            return f.read().strip()[:8] or "?"
    except Exception:
        return "?"


# ---------------- library: songs already on the PC ----------------
LOCK = threading.RLock()
LIB_BAK = os.path.join(CFG["songs"], "library.bak.json")       # a spare copy of the list, at most half an hour old
BAK = {"n": 0}                                                 # how many songs the spare copy holds


def load_lib():
    """The song list: library.json, or the spare copy when that can't be read. Dec 14, 9 am: the PC went off
    suddenly, library.json came back unreadable, and the player started from nothing: it rebuilt the list from the
    song files (which know only title, id and folder) and saved that over the old one, so every song's channel,
    length and genre was gone. Now an unreadable list is kept aside (library.broken-<when>.json) and the spare is
    used; only when both are gone does the folder scan rebuild it."""
    for path in (LIB_FILE, LIB_BAK):
        if not os.path.exists(path):
            continue
        err = None
        for i in range(6):                                     # (another program holding it for a moment at start-up)
            try:
                with open(path, encoding="utf-8") as f:
                    d = json.load(f)
                if not isinstance(d, dict):
                    raise ValueError("not a song list")
                err = None
                break
            except OSError as ex:
                err = ex
                time.sleep(0.5)
            except Exception as ex:
                err = ex
                break
        if err is None:
            if d or path == LIB_BAK:
                if path == LIB_BAK:
                    log("library: using the spare copy,", len(d), "songs")
                    BAK["n"] = len(d)
                return d
            continue                                           # an empty list: see if the spare has more
        log("library:", os.path.basename(path), "can't be read (" + str(err)[:80] + "), keeping it aside")
        try:
            shutil.copyfile(path, os.path.join(CFG["songs"], "library.broken-%s%s.json" % (time.strftime("%Y%m%d-%H%M%S"), "" if path == LIB_FILE else "-spare")))
        except OSError:
            pass
    return {}


LIB = load_lib()                                               # "ytid": {title, channel, kind, dur, file, added}


def scan_library():
    """Songs in the folder that the library doesn't list (copied from the old PC, or a library.json that got
    overwritten): add them back. Files are "Title---youtubeid.mp4" in a "karaoke" or "video" folder."""
    added = 0
    fix_ids()
    with LOCK:
        was_empty = not LIB
        for kind in ("karaoke", "video", ""):                 # "": loose in the main folder (kind from the title)
            folder = os.path.join(CFG["songs"], kind) if kind else CFG["songs"]
            if not os.path.isdir(folder):
                continue
            for fn in os.listdir(folder):
                # the id is read the way yt_of() and the word finder read it (the first "---" that an id and the
                # ending follow), so an id that begins with "-" stays whole: "Title----j5BEmMk7Ro.mp4" is "Title" +
                # "-j5BEmMk7Ro". Read greedily (Dec 14) 46 songs came out as "Title-" + "j5BEmMk7Ro": no words matched.
                m = re.search(r"---([\w-]{6,})\.(mp4|mkv|webm)$", fn)
                if not m or not fn[:m.start()].strip():
                    continue
                title, yt = fn[:m.start()].strip(), m.group(1)
                path = os.path.join(folder, fn)
                x = LIB.get(yt)
                if x and x.get("file") and os.path.exists(x["file"]):
                    continue
                if x:
                    x["file"] = path                          # moved: just fix where it is
                else:
                    k = kind or ("karaoke" if "karaoke" in title.lower() else "video")
                    LIB[yt] = {"title": title, "channel": "", "kind": k, "dur": 0, "file": path, "added": os.path.getmtime(path)}
                added += 1
        if added:
            save_lib()
    if added:
        log("library: found", added, "songs in the folder" + (" (the list was gone: rebuilt from the song files)" if was_empty else ""))
    return added


def fix_ids():
    """Songs the Dec 14 rebuild listed under a cut-off id (the id begins with "-" and the dash went to the title):
    put each under its real id, the one in its file name."""
    moved = 0
    with LOCK:
        for y, v in list(LIB.items()):
            real = yt_of(os.path.basename(v.get("file") or ""))
            if real and real != y and real.endswith(y) and set(real[:-len(y)]) == {"-"}:
                if real not in LIB:
                    v["title"] = re.sub(r"\s*-+$", "", v.get("title") or "")
                    LIB[real] = v
                del LIB[y]
                moved += 1
        if moved:
            save_lib()
    if moved:
        log("library: put", moved, "songs back under their real ids (ids that begin with a dash)")
    return moved


def save_lib():
    """Write the library file. Windows won't swap the new file in while another program (the word finder) is reading
    the old one ("[WinError 5] Access is denied"); that used to make a song that had downloaded fine count as a failed
    download. So: try again for a couple of seconds, and if it still can't, leave it (the next save writes
    everything anyway; the library in memory is right)."""
    with LOCK:
        tmp = LIB_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(LIB, f)
            f.flush()
            os.fsync(f.fileno())                               # on the disk for real before it takes the old file's place
        for i in range(10):                                    # (a power cut just after a swap used to leave an empty file)
            try:
                os.replace(tmp, LIB_FILE)
                backup_lib()
                return True
            except OSError as ex:
                err = ex
                time.sleep(0.25)
        log("library file is busy, saving it next time:", err)
        return False


def backup_lib():
    """Keep a spare copy of the list (library.bak.json), refreshed at most every half hour and never with a list that
    has suddenly lost a fifth of its songs. (Call with LOCK held.)"""
    try:
        if os.path.exists(LIB_BAK) and time.time() - os.path.getmtime(LIB_BAK) < 1800:
            return
        if len(LIB) < 0.8 * BAK["n"]:
            return
        tmp = LIB_BAK + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(LIB, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, LIB_BAK)
        BAK["n"] = len(LIB)
    except Exception as ex:
        log("library: couldn't refresh the spare copy:", ex)


def lib_items():
    """A copy of the library to walk through. Walking LIB itself while a download adds a song stops with "dictionary
    changed size during iteration" (Dec 14, 4:13 am: that ended the night's batch a fifth of the way in, before any
    sing-along was fetched)."""
    with LOCK:
        return list(LIB.items())


def have(yt):
    x = LIB.get(yt)
    return x if x and x.get("file") and os.path.exists(x["file"]) else None


def search(q, kind):
    """Songs for a search: on the PC already first, then YouTube, best match first."""
    kind = "video" if kind == "video" else "karaoke"
    if HOME:                                                   # travelling: home's library and home's search
        res = travel_search(q, kind)
        if res is not None:
            return res                                        # (home not answering: what's on this PC, then YouTube, as below)
    want = norm(q)
    local = [dict(v, yt=k, have=True, score=10.0) for k, v in lib_items()
             if v.get("kind") == kind and want and all(w in norm(v.get("title")) for w in want.split()) and have(k)
             and k not in TRIES.get("_wrong", [])][:8]
    asks_cover = "cover" in want.split()[-2:]
    for r in local:                                           # a copy on the PC isn't good just because it's here
        if kind == "video" and not asks_cover and (someone_else(r.get("title"), r.get("channel")) or never(r.get("title"), q) or COVER.search(r.get("title") or "")):
            r["score"], r["other"] = 0.5, True                # somebody else singing: after everything YouTube has
        elif WORDS_OK["ok"].get(r["yt"]):
            r["score"] = 11.0                                 # words checked: before a copy that isn't
        if r["yt"] in TRIES.get("_chosen", []):
            r["score"], r["chosen"] = 20.0, True              # the owner said "this version": always first
            r.pop("other", None)
    local.sort(key=lambda r: -r["score"])
    poor = [r for r in local if r["score"] < 1]
    local = [r for r in local if r["score"] >= 1][:5]
    # sing along: the music video first; no good video -> the official audio (album cover) or what YouTube has
    queries = [f"{q} karaoke"] if kind == "karaoke" else [f"{q} official music video", f"{q} official audio"]
    out = ""
    for query in queries:
        try:
            out += subprocess.run([YTDLP, "-j", "--flat-playlist", "--no-warnings", f"ytsearch10:{query}"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                                  **({"creationflags": HIDE} if HIDE else {})).stdout
        except Exception as e:
            log("search failed:", e)
    found = []
    for line in out.splitlines():
        try:
            j = json.loads(line)
        except ValueError:
            continue
        if not j.get("id") or not j.get("title") or j["id"] in TRIES.get("_wrong", []):
            continue                                          # ("wrong version", said the owner: never offered again)
        r = {"yt": j["id"], "title": j["title"], "channel": j.get("channel") or j.get("uploader") or "",
             "dur": int(j.get("duration") or 0), "kind": kind, "have": bool(have(j["id"])),
             "thumb": f"https://i.ytimg.com/vi/{j['id']}/mqdefault.jpg"}
        r["score"] = rank({"title": r["title"], "channel": r["channel"], "duration": r["dur"]}, kind, q)
        r["trusted"] = kind != "video" or (trusted_channel(r["title"], r["channel"], q) and not never(r["title"], q) and not other_take(r["title"])
                                           and not someone_else(r["title"], r["channel"]))
        if kind == "video" and someone_else(r["title"], r["channel"]):
            r["other"] = True
        qw = [w for w in want.split() if len(w) > 2]          # the song and artist asked for must be in it
        if qw:
            hit = sum(w in norm(r["title"] + " " + r["channel"]) for w in qw) / len(qw)
            r["score"] += 2 if hit == 1 else -4 if hit < 0.6 else 0
        if r["yt"] in TRIES.get("_chosen", []) and r["score"] > -3:
            r["score"], r["chosen"] = 20.0, True
        found.append(r)
    uniq = {}
    for r in found:
        uniq.setdefault(r["yt"], r)
    found = list(uniq.values())
    found.sort(key=lambda r: -r["score"])                     # stable: YouTube's order breaks ties
    seen = {r["yt"] for r in local + poor}
    res = local + [r for r in found if r["yt"] not in seen and r["score"] > -3][:10] + poor[:2]
    wait = dl_backlog() + dl_avg()
    for r in res:
        r.setdefault("thumb", f"https://i.ytimg.com/vi/{r['yt']}/mqdefault.jpg")
        r["song"] = song_with_artist(r["title"], r.get("channel", ""))
        if r.get("have") and r["yt"] in WORDS_OK["ok"]:       # already on the PC: are its words good to go?
            r["words"] = WORDS_OK["ok"][r["yt"]]
        r["ready_in"] = 0 if r.get("have") else int(round(wait))
    return res


# ---------------- the line ----------------
STATE = {"queue": [], "now": None, "volume": 0.8, "seq": 0, "cmd": None,      # now: entry being played (or in its intro)
         "player": {"pos": 0.0, "paused": False, "at": 0.0, "id": None, "dur": 0.0}, "history": [],
         "quiet_since": time.time(), "open_mic_gap": 0.0, "open_mic_recent": []}


def song_with_artist(title, channel=""):
    """What the TV and phones show as the song. Song-only titles from an artist's own or "- Topic" channel
    ("No Vacancy" on "Treaty Oak Revival - Topic") get the artist added (Andrew, Dec 18: the name was missing)."""
    s = song_name(title)
    if re.search(r"\s[-–—]\s", s) or not channel:
        return s
    a = re.sub(r"\s*-\s*topic$|vevo$|\s*(official|music|records|tv)$", "", channel.strip(), flags=re.I).strip()
    if " " not in a:                                          # "BaileyZimmermanVEVO" -> "Bailey Zimmerman"
        a = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", a)
    if not a or len(a) > 40 or a.lower() in s.lower() or "karaoke" in a.lower() or "lyric" in a.lower():
        return s
    return f"{a} - {s}"


def new_entry(who, yt, title, kind, channel="", dur=0):
    return {"id": uuid.uuid4().hex[:10], "who": (who or "").strip()[:30] or "Guest", "yt": yt, "title": title,
            "song": song_with_artist(title, channel), "kind": kind, "channel": channel, "dur": dur, "added": time.time(),
            "alt": None, "alt_kind": "video" if kind == "karaoke" else "karaoke", "status": "ready" if have(yt) else "getting",
            "progress": 0.0, "err": ""}


def add(who, yt, title, kind, channel="", dur=0):
    if not re.match(r"^[\w-]{6,20}$", yt or ""):
        raise ValueError("That's not a song I can get")
    e = new_entry(who, yt, title, "video" if kind == "video" else "karaoke", channel, dur)
    with LOCK:
        STATE["queue"].append(e)
    DL.want(yt, title, e["kind"], channel, dur)
    threading.Thread(target=find_alt, args=(e,), daemon=True).start()
    return e


# ---- who's next survives an update or a restart (Andrew, Dec 25: "If I update will it keep who's next") ----
# The line lived only in memory: the Update Karaoke button, a restart or a crash emptied it. Now it is written to
# line.json whenever it changes (and once a minute, as a sign of life), and read back at start if it is less than 45
# minutes old (older = another night). The song that was playing goes back to the front and starts over. The open
# mic's own songs aren't kept. apply.ps1 writes the same file from /api/state just before it stops the player, so
# updating FROM a version that didn't keep the line (173 and older) keeps it too.
LINE_FILE = os.path.join(HERE, "line.json")   # the player's own folder: it may change files there even when apply.ps1 (SYSTEM)
                                              # made them. v174 kept it one folder up, where the player can't replace a file
                                              # SYSTEM made: on Karaoke Go the line was restored once and never saved again.
LINE_KEEP_MIN = 45


def line_items():
    with LOCK:
        es = ([STATE["now"]] if STATE.get("now") else []) + list(STATE["queue"])
        return [{"who": e.get("who", ""), "yt": e.get("yt", ""), "title": e.get("title", ""), "kind": e.get("kind", "karaoke"),
                 "channel": e.get("channel", ""), "dur": e.get("dur", 0)} for e in es if e.get("yt") and not e.get("open_mic")]


def line_restore():
    try:
        with open(LINE_FILE, encoding="utf-8-sig") as f:      # (apply.ps1 writes it with a byte-order mark)
            d = json.load(f)
        items = d.get("items") or []
        if isinstance(items, dict):                            # (PowerShell writes a list of one as the one)
            items = [items]
        age = time.time() - float(d.get("at") or 0)
    except Exception:
        return
    if not items or not 0 <= age < LINE_KEEP_MIN * 60:
        return
    n = 0
    for x in items[:40]:
        try:
            yt = str(x.get("yt") or "")
            ch = str(x.get("channel") or "") or (LIB.get(yt) or {}).get("channel", "")
            add(str(x.get("who") or ""), yt, str(x.get("title") or yt), str(x.get("kind") or "karaoke"), ch, int(float(x.get("dur") or 0)))
            n += 1
        except Exception as ex:
            log("who's next: couldn't put one back:", ex)
    if n:
        log(f"who's next is back after the restart: {n} song(s), the line was {round(age / 60, 1)} min old")


def line_keeper():
    time.sleep(1)                                              # (the song list is loaded at start; the server is coming up)
    line_restore()
    last, at = None, 0.0
    while True:
        time.sleep(2)
        try:
            items = line_items()
            if items != last or (items and time.time() - at > 60):
                with open(LINE_FILE + ".tmp", "w", encoding="utf-8") as f:
                    json.dump({"at": time.time(), "items": items}, f)
                os.replace(LINE_FILE + ".tmp", LINE_FILE)
                last, at = items, time.time()
        except Exception as ex:
            log("who's next: couldn't save the line:", ex)
            time.sleep(30)


def find_alt(e):
    """Line up the other version of this song (music video <-> karaoke) in the background, so a switch is quick."""
    try:
        res = [r for r in search(e["song"], e["alt_kind"]) if r["score"] >= 0 and r.get("trusted", True) and r["yt"] not in TRIES.get("_retired", [])]
        if res:
            e["alt"] = res[0]["yt"]
            e["alt_meta"] = (res[0]["title"], res[0].get("channel", ""), res[0].get("dur", 0))
            if HOME:                                          # travelling: every song is a copy over the link, so the other
                return                                        # version is only fetched when somebody asks for the switch
            # a sing along's karaoke version carries its timing and fill: get it right after the guest's video, not later
            DL.want(res[0]["yt"], res[0]["title"], e["alt_kind"], res[0]["channel"], res[0]["dur"], low=e["alt_kind"] != "karaoke")
    except Exception as ex:
        log("alt search failed:", ex)


def entry_file(e):
    x = have(e["yt"])
    return x["file"] if x else None


def public(e, tl=None):
    if not e:
        return None
    x = have(e["yt"]) or {}
    r_, w_, s_ = (tl or {}).get(e["id"], (None, None, None))
    return {"id": e["id"], "who": e["who"], "title": e["title"], "song": e["song"], "kind": e["kind"], "yt": e["yt"],
            "open_mic": bool(e.get("open_mic")),
            "status": e["status"], "progress": round(e.get("progress", 0)), "err": e.get("err", ""),
            "dur": x.get("dur") or e.get("dur") or 0, "alt_ready": bool(e.get("alt") and have(e["alt"])),
            "switching": bool(e.get("switch_to")), "file": x.get("file", ""),
            "ready_in": secs(r_), "words_in": secs(w_), "starts_in": secs(s_)}


# ---------------- how long until each song is ready / starts ----------------
DL_TIMES = []                                                 # seconds the last downloads took
DL_FAILED = {}                                                # youtube id -> when its download last failed (a traveller is told)


class Sorry(RuntimeError):
    """A download that failed for a reason worth telling the guest in its own words."""
WF = {"at": 0, "st": {}}                                      # the word finder's /status, refreshed every few seconds


WORDS_OK = {"at": 0, "ok": {}}                                # {youtube id: 1 words good to go / 0 not yet}, from the word finder


def word_finder_loop():
    while True:
        try:
            with urllib.request.urlopen(WF_URL + "/status", timeout=3) as r:
                WF.update(st=json.loads(r.read() or b"{}"), at=time.time())
        except Exception:
            WF["st"] = {}
        if time.time() - WORDS_OK["at"] > 90:
            WORDS_OK["at"] = time.time()
            try:
                with urllib.request.urlopen(WF_URL + "/ok", timeout=20) as r:
                    WORDS_OK["ok"] = json.loads(r.read() or b"{}")
            except Exception:
                pass
        time.sleep(4)


def needs_fix(e):
    """True for a sing-along whose words fail their grade and that voice timing can still fix: it's treated like a
    brand-new song (held until its words are right), not played with words everyone can see are off."""
    if not e or not CFG.get("fix_first", True) or e.get("kind") != "video" or e.get("no_fix") or time.time() - WF["at"] > 15:
        return False
    return e.get("yt") in ((WF["st"] or {}).get("fixable") or ())


def words_pending(e):
    """True while the word finder is still lining up this song's words (it's in its line or working on it), or while
    it's fixing words that failed their grade."""
    if not e or time.time() - WF["at"] > 15:                  # word finder not answering: don't wait on it
        return False
    base = os.path.basename(entry_file(e) or "")
    return ((WF["st"] or {}).get("files") or {}).get(base) in ("queued", "working") or needs_fix(e)


def words_eta(e):
    """About how many seconds until the word finder has this song's words (its line, then its average time)."""
    st = WF["st"] or {}
    if needs_fix(e):                                          # voice timing: about five minutes a song on this PC
        return float(st.get("voice_secs") or 300)
    avg = float(st.get("avg_video" if e.get("kind") == "video" else "avg_karaoke") or st.get("avg") or 60)
    base = os.path.basename(entry_file(e) or "")
    state = (st.get("files") or {}).get(base)
    if state == "working":
        return max(5.0, avg - float(st.get("busy_for") or 0))
    ahead = sum(1 for f in (st.get("order") or []) if f != base and (st.get("files") or {}).get(f) in ("queued", "working"))
    return max(5.0, avg * (ahead + 1))


def dl_avg():
    t = sorted(DL_TIMES)
    return t[len(t) // 2] if t else 45.0


def dl_backlog():
    """Seconds until a new download could start (what's getting now, plus what's waiting ahead of it)."""
    a, wait = DL.active, 0.0
    if a and not a.get("low"):
        wait += max(3.0, a.get("eta") or 0, dl_avg() - (time.time() - a.get("t0", time.time())))
    wait += dl_avg() * sum(1 for j in DL.jobs if j["status"] == "waiting" and not j["low"])
    return wait


def timeline():
    """{entry id: (ready_in, words_in, starts_in)} in seconds; None where we can't tell. Call with LOCK held."""
    avg_dl, out = dl_avg(), {}
    ready_at, t = {}, 0.0
    a = DL.active
    if a:
        t = max(3.0, a.get("eta") or 0, avg_dl - (time.time() - a.get("t0", time.time())))
        ready_at[a["yt"]] = t
    for j in sorted([j for j in DL.jobs if j["status"] == "waiting"], key=lambda j: j["low"]):
        t += avg_dl
        ready_at.setdefault(j["yt"], t)
    wf = WF["st"] or {}
    wavg = float(wf.get("avg") or 90)
    files, order = wf.get("files") or {}, wf.get("order") or []
    kavg = lambda k: float(wf.get("avg_video" if k == "video" else "avg_karaoke") or wavg)
    busy_left = max(5.0, wavg - float(wf.get("busy_for") or 0)) if wf.get("busy") else 0.0
    intro = float(CFG["intro_secs"])
    now = STATE["now"]
    clock = 0.0
    if now:
        d = float((have(now["yt"]) or {}).get("dur") or now.get("dur") or 210)
        if now.get("phase") == "intro":
            clock = max(0.0, intro - (time.time() - now.get("phase_at", 0))) + d
        else:
            clock = max(0.0, d - player_pos())
    for e in STATE["queue"]:
        x = have(e["yt"])
        ready = 0.0 if x else ready_at.get(e["yt"])
        if e["status"] == "failed":
            ready = None
        words = None
        if x:
            base = os.path.basename(x["file"])
            st = files.get(base)
            if st == "ready":
                words = 0.0
            elif st == "working":
                words = busy_left
            elif st == "queued":
                words = busy_left + wavg * order.index(base) + kavg(e["kind"]) if base in order else busy_left + kavg(e["kind"])
        elif ready is not None and wf:
            words = ready + kavg(e["kind"])
        start = max(clock, ready if ready is not None else clock)
        out[e["id"]] = (ready, words, start + intro)
        clock = start + intro + float((x or {}).get("dur") or e.get("dur") or 210)
    return out


def secs(v):
    return None if v is None else int(round(v))


# ---------------- downloads ----------------
class Downloader:
    def __init__(self):
        self.jobs = []                                        # {yt,title,kind,channel,dur,low,status,progress,err}
        self.running = []                                     # being fetched right now
        # two lanes: one takes anything, one only guests' songs -- so a guest never waits behind a background download
        threading.Thread(target=self.loop, daemon=True).start()
        threading.Thread(target=self.loop, args=(True,), daemon=True).start()

    @property
    def active(self):
        """The download a guest is waiting on (else the background one), for the countdowns."""
        r = list(self.running)
        return next((j for j in r if not j["low"]), r[0] if r else None)

    def want(self, yt, title, kind, channel="", dur=0, low=False):
        if have(yt):
            self.done_one(yt)
            return
        with LOCK:
            j = next((j for j in self.jobs if j["yt"] == yt), None)
            if j:
                if not low and j["low"]:
                    j["low"] = False                          # someone wants it now: jump ahead of background fetches
                return
            self.jobs.append({"yt": yt, "title": title, "kind": kind, "channel": channel, "dur": dur, "low": low,
                              "status": "waiting", "progress": 0.0, "err": ""})

    def status(self):
        """PiKaraoke's /queue/downloads: guests' songs still being fetched (background versions left out)."""
        def info(j):
            return {"title": j["title"], "user": next((e["who"] for e in STATE["queue"] if e["yt"] == j["yt"]), ""),
                    "progress": round(j["progress"])}
        with LOCK:
            act = self.active if self.active and not self.active["low"] else None
            pend = [info(j) for j in self.jobs if not j["low"] and j is not act]
        return {"active": info(act) if act else None, "pending": pend, "errors": []}

    def loop(self, guests_only=False):
        while True:
            try:
                self.one(guests_only)
            except Exception as ex:                            # whatever happens, this thread keeps going:
                log("download loop:", repr(ex)[:200])          # without it nothing is fetched until the player restarts
                time.sleep(2)

    def one(self, guests_only=False):
        if True:
            with LOCK:
                todo = sorted([j for j in self.jobs if j["status"] == "waiting" and not (guests_only and j["low"])], key=lambda j: j["low"])
                j = todo[0] if todo else None
                if j and j["low"] and free_gb() < MIN_FREE_GB:  # disk getting full: drop the background ones
                    self.jobs = [x for x in self.jobs if not (x["low"] and x["status"] == "waiting")]
                    log(f"disk low ({free_gb():.1f} GB): background downloads dropped")
                    j = None
                if j:
                    j["status"] = "getting"
                    self.running.append(j)
            if not j:
                time.sleep(0.25 if guests_only else 1)
                return
            try:
                j["t0"] = time.time()
                was_low = j["low"]
                self.fetch(j)
                if not was_low:                                # guests' songs only: background ones go slowly on purpose
                    DL_TIMES.append(time.time() - j["t0"])     # how long a song takes to get on this PC
                    del DL_TIMES[:-12]
                with LOCK:
                    self.jobs.remove(j)
                self.done_one(j["yt"])
            except Exception as ex:
                log("download failed:", j["title"], ex)
                DL_FAILED[j["yt"]] = time.time()
                with LOCK:
                    if j in self.jobs:
                        self.jobs.remove(j)
                    for e in STATE["queue"]:
                        if e["yt"] == j["yt"]:
                            e["status"], e["err"] = "failed", str(ex) if isinstance(ex, Sorry) else "Couldn't get this one. Try another version."
            finally:
                with LOCK:
                    if j in self.running:
                        self.running.remove(j)

    def progress(self, j, pct):
        j["progress"] = float(pct)
        for e in STATE["queue"]:
            if e["yt"] == j["yt"]:
                e["progress"] = j["progress"]

    def from_home(self, j):
        """Travelling: copy this song from the karaoke PC at home (which fetches it first if it doesn't have it).
        True = it's here now. False = home can't be reached and it's a karaoke version, which carries its own words:
        get that straight from YouTube like any PC would. Anything else that goes wrong is an error (the guest sees
        "couldn't get this one")."""
        t0 = time.time()
        TRAVEL["want"][j["yt"]] = {k: j.get(k) for k in ("yt", "title", "kind", "channel", "dur")}
        TRAVEL_NOW.set()
        try:
            while True:                                        # 1. until home has the video
                fresh = time.time() - TRAVEL["at"] < 15
                s = TRAVEL["songs"].get(j["yt"]) if fresh else None
                if s and s.get("have"):
                    break
                if s and s.get("err"):
                    raise RuntimeError("home couldn't get it: " + str(s["err"])[:80])
                if s:
                    self.progress(j, 0.4 * float(s.get("progress") or 0))
                if not fresh and (time.time() - t0 > 25 or time.time() - TRAVEL["bad_since"] > 40):   # (40: it was down already)
                    if j["kind"] == "karaoke":
                        log("can't reach home: getting", j["title"], "straight from YouTube")
                        return False
                    log("can't reach home, and a sing-along needs its words from there:", j["title"])
                    raise Sorry("Can't reach home for this one right now. Try its karaoke version.")
                if time.time() - t0 > 900:
                    raise RuntimeError("home took too long")
                time.sleep(1)
                TRAVEL_NOW.set()                               # (while someone waits, ask home every second or so)
            rel = str(s.get("rel") or "")
            name = os.path.basename(rel)
            if not re.match(r".+---[\w-]{6,}\.(mp4|mkv|webm)$", name) or ".." in rel:
                raise RuntimeError("home sent an odd file name")
            folder = os.path.join(CFG["songs"], j["kind"])
            os.makedirs(folder, exist_ok=True)
            dest, part = os.path.join(folder, name), os.path.join(folder, name + ".part")
            size, tries = int(s.get("size") or 0), 0
            while True:                                        # 2. the copy, picked up where it stopped if the link drops
                done = os.path.getsize(part) if os.path.exists(part) else 0
                if size and done >= size:
                    break
                try:
                    req = urllib.request.Request(HOME + "/media/" + urllib.parse.quote(rel),
                                                 headers={"Range": f"bytes={done}-", "User-Agent": "barkaoke-travel"})
                    with DIRECT.open(req, timeout=30) as r:
                        more = r.status == 206 and done > 0
                        if not more:
                            done = 0
                        with open(part, "ab" if more else "wb") as f:
                            while True:
                                chunk = r.read(256 * 1024)
                                if not chunk:
                                    break
                                f.write(chunk)
                                done += len(chunk)
                                self.progress(j, 40 + 60 * done / max(size, done, 1))
                    if not size:
                        size = done
                except Exception as ex:
                    tries += 1
                    if tries >= 6:
                        raise RuntimeError(f"the copy from home kept stopping ({type(ex).__name__})")
                    time.sleep(2)
            if os.path.getsize(part) != size:
                os.remove(part)
                raise RuntimeError("the copy from home came out the wrong size")
            os.replace(part, dest)
            with LOCK:
                LIB[j["yt"]] = {"title": j["title"], "channel": j["channel"], "kind": j["kind"], "dur": j["dur"],
                                "file": dest, "added": time.time(), "dl_secs": round(time.time() - t0, 1),
                                "auto": bool(j.get("low")), "from_home": True}
                save_lib()
            log("got", j["title"], f"from home ({size / 1e6:.0f} MB in {time.time() - t0:.0f} s)")
            return True
        finally:
            TRAVEL["want"].pop(j["yt"], None)

    def fetch(self, j):
        if HOME and self.from_home(j):
            return
        t_dl = time.time()
        folder = os.path.join(CFG["songs"], j["kind"])
        os.makedirs(folder, exist_ok=True)
        safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", j["title"])[:90].strip() or j["yt"]
        out = os.path.join(folder, f"{safe}---{j['yt']}.%(ext)s")   # "Title---id.mp4": the word finder reads the title
        h = int(CFG["height"])
        fmt = (f"bv*[height<={h}][vcodec^=avc1]+ba[ext=m4a]/b[height<={h}][ext=mp4]/bv*[height<={h}]+ba/b[height<={h}]/b")
        cmd = [YTDLP, "--no-playlist", "--newline", "--no-warnings", "-f", fmt, "--merge-output-format", "mp4"] + \
              ([] if j.get("low") else ["-N", "4"]) + [                     # a guest's song: 4 pieces at once, faster
               "--ffmpeg-location", FFMPEG, "-o", out, "https://www.youtube.com/watch?v=" + j["yt"]]
        kw = {"creationflags": HIDE | (0x40 if j.get("low") else 0)} if os.name == "nt" else {}   # hidden; background ones at idle priority,
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,   # same as the word finder
                             encoding="utf-8", errors="replace", **kw)
        for line in p.stdout:
            m = re.search(r"\[download\]\s+([\d.]+)%", line)
            e_ = re.search(r"ETA\s+(?:(\d+):)?(\d+):(\d+)", line)
            if e_:
                j["eta"] = int(e_.group(1) or 0) * 3600 + int(e_.group(2)) * 60 + int(e_.group(3))
            if m:
                j["progress"] = float(m.group(1))
                for e in STATE["queue"]:
                    if e["yt"] == j["yt"]:
                        e["progress"] = j["progress"]
        if p.wait() != 0:
            raise RuntimeError("yt-dlp exit %s" % p.returncode)
        hits = [f for f in os.listdir(folder) if f.endswith(f"---{j['yt']}.mp4")]
        if not hits:
            raise RuntimeError("no mp4 came out")
        if silent(os.path.join(folder, hits[0])):            # an upload YouTube muted: useless, get another
            self.no_sound(j, os.path.join(folder, hits[0]))
            return
        with LOCK:
            LIB[j["yt"]] = {"title": j["title"], "channel": j["channel"], "kind": j["kind"], "dur": j["dur"],
                            "file": os.path.join(folder, hits[0]), "added": time.time(),
                            "dl_secs": round(time.time() - t_dl, 1),     # for the song's report card (speed)
                            "auto": bool(j.get("low"))}                   # fetched ahead of time (not a guest's own pick)
            save_lib()
        log("got", j["title"])

    def no_sound(self, j, f):
        """The upload that just came down has no sound (YouTube mutes some uploads for copyright; Dec 13: "Zach Bryan -
        I Remember Everything ... Official Audio" played in silence). Never use it again; a song someone picked gets the
        next best upload in its place, a song fetched ahead of time is fetched again by the next batch."""
        log("no sound in this upload, getting another:", j["title"])
        with LOCK:
            no_sound_mark(j["yt"])
            mine = [e for e in ([STATE["now"]] if STATE.get("now") else []) + STATE["queue"] if e.get("yt") == j["yt"]]
        try:
            os.remove(f)
        except OSError:
            pass
        if not mine:
            return
        song = song_name(j["title"])
        alt = next((r for r in search(song, j["kind"]) if r["yt"] != j["yt"] and not r.get("other")), None) if song else None
        for e in mine:
            if alt:
                try:
                    swap(e["id"], alt["yt"], alt["title"], alt.get("channel", ""), int(alt.get("dur") or 0))
                    continue
                except Exception as ex:
                    log("no sound: couldn't swap:", ex)
            e["status"], e["err"] = "failed", "This upload has no sound. Try another version."

    def done_one(self, yt):
        with LOCK:
            for e in STATE["queue"] + ([STATE["now"]] if STATE["now"] else []):
                if e["yt"] == yt and e["status"] != "ready":
                    e["status"], e["progress"] = "ready", 100.0
                if e.get("switch_to") == yt:                  # a switch was waiting for this version: do it now
                    do_switch(e)


DL = Downloader()


# ---------------- getting popular songs ready ahead of time ----------------
PREP = {"running": False, "at": None, "asked": 0, "queued": 0, "done": 0, "now": "", "missed": []}
MIN_FREE_GB = 5.0                                             # background downloads stop when the disk gets this low


TRIES_FILE = os.path.join(CFG["songs"], "tries.json")        # song -> YouTube ids already tried for it
try:
    with open(TRIES_FILE, encoding="utf-8") as f:
        TRIES = json.load(f)
except Exception:
    TRIES = {}


def yt_of(base):
    m = re.search(r"---([\w-]{6,})\.\w+$", base or "")
    return m.group(1) if m else None


def better_version(base, kind):
    """The word finder graded this song poorly even after a careful look: fetch the next-best version of it from a
    different upload (in the background), so it can try that one. Returns the new YouTube id or None."""
    yt = yt_of(base)
    title = (LIB.get(yt) or {}).get("title") or re.sub(r"---[\w-]{6,}\.\w+$", "", base)
    name = song_name(title)
    key = norm(name)
    tried = set(TRIES.get(key, [])) | set(TRIES.get("_retired", [])) | {y for y, v in lib_items() if v.get("kind") == kind and norm(song_name(v.get("title"))) == key}
    if yt:
        tried.add(yt)
    res = [r for r in search(name, kind) if r["yt"] not in tried and not r.get("have") and r["score"] >= 0 and r.get("trusted", True)]
    TRIES[key] = sorted(tried | ({res[0]["yt"]} if res else set()))
    with open(TRIES_FILE, "w", encoding="utf-8") as f:
        json.dump(TRIES, f)
    if not res:
        return None
    r = res[0]
    DL.want(r["yt"], r["title"], kind, r.get("channel", ""), r.get("dur", 0), low=True)
    log(f"better: trying another {kind} upload of {name}: {r['title']}")
    return r["yt"]


def purge_junk():
    """Sing-along videos picked before the stricter check (stock footage, fan uploads): move them out."""
    for yt, x in list(LIB.items()):
        if x.get("kind") != "video":
            continue
        if not x.get("channel") or x.get("kept"):             # who posted it isn't known (a rebuilt list), or it was here
            continue                                          # before the Dec 14 rebuild and had passed already: it stays
        if someone_else(x.get("title"), x.get("channel")) and not x.get("asked_cover"):
            if retire(x.get("file") or ""):                   # a talent show contestant: nobody means to pick these
                log("somebody else singing it, retired:", x["title"], "/", x.get("channel"))
            continue
        if x.get("auto") is False or yt in TRIES.get("_chosen", []):
            continue                                          # a guest picked this one on purpose: it stays
        stranger = not trusted_channel(x.get("title"), x.get("channel"))
        if NEVER_RECORD.search(x.get("title") or "") or (other_take(x.get("title")) and stranger) or (x.get("channel") and rank({"title": x["title"], "channel": x["channel"], "duration": x.get("dur")}, "video") <= -3):
            if retire(x.get("file") or ""):
                log("junk upload retired:", x["title"], "/", x["channel"])


def song_key(title):
    """One song, however its uploads are titled ("Nine Ball (Official Audio) | Country Music" = "Nine Ball")."""
    return norm(song_name(title)).replace(" ", "").replace("'", "")


def keep_score(yt, x):
    """Which copy of a song to keep (bigger wins): the owner's pick, a guest's on-purpose pick, words good to go,
    the artist's own channel / label / VEVO (sing-alongs) or a known karaoke channel (karaoke), who posted it known,
    and its search score last."""
    ch = (x.get("channel") or "").lower()
    if x.get("kind") == "karaoke":
        good_ch = any(k in ch for k in KARAOKE_CHANNELS)
    else:
        good_ch = trusted_channel(x.get("title"), x.get("channel"))
    try:
        sc = rank({"title": x.get("title") or "", "channel": x.get("channel") or "", "duration": x.get("dur")}, x.get("kind") or "video")
    except Exception:
        sc = 0
    return (yt in TRIES.get("_chosen", []), x.get("auto") is False, bool(WORDS_OK["ok"].get(yt)), bool(good_ch),
            bool(x.get("channel")), sc)


def purge_doubles():
    """The rule (Andrew, Dec 17): one copy of each song per kind (one karaoke track, one sing-along). The best copy
    (keep_score) stays; the others go to 'retired' (moved, not deleted) and that upload is never fetched again by
    itself. Runs every 10 minutes, so a second copy that comes in later is sorted out too. A copy someone is about to
    sing, or the owner's own pick, is never moved (retire() checks)."""
    groups = {}
    for yt, x in list(LIB.items()):
        if x.get("kind") not in ("karaoke", "video") or not x.get("file") or not os.path.exists(x["file"]):
            continue
        if not re.search(r"\s[-–—]\s", song_name(x.get("title"))):
            continue                                          # no artist in the name: two songs could share it, leave it
        k = song_key(x.get("title"))
        if k:
            groups.setdefault((x["kind"], k), []).append((yt, x))
    moved = 0
    for (kind, k), lst in groups.items():
        if len(lst) < 2:
            continue
        lst.sort(key=lambda p: keep_score(p[0], p[1]), reverse=True)
        for yt, x in lst[1:]:
            try:
                if retire(x["file"]):
                    moved += 1
                    log("double:", kind, x.get("title"), "/", x.get("channel"), "-> kept", lst[0][1].get("title"), "/", lst[0][1].get("channel"))
            except Exception as ex:                           # Windows won't move a file that's open: next round
                log("double: couldn't move", x.get("title"), ex)
    if moved:
        log(f"doubles: {moved} extra copies moved to 'retired'")


RETIRED_DAYS = 30


def retired_clean():
    """Andrew, Dec 17: retired copies are deleted for good a month after they were retired. A moved file keeps its
    old date, so the day each one arrived is written down in retired\\_when.json (files already there start their
    month the first time this sees them)."""
    dest = os.path.join(CFG["songs"], "retired")
    if not os.path.isdir(dest):
        return
    book = os.path.join(dest, "_when.json")
    try:
        with open(book, encoding="utf-8") as f:
            when = json.load(f)
    except Exception:
        when = {}
    now, gone, keep = time.time(), 0, {}
    for name in os.listdir(dest):
        path = os.path.join(dest, name)
        if name == "_when.json" or not os.path.isfile(path):
            continue
        t = float(when.get(name) or now)
        if now - t > RETIRED_DAYS * 86400:
            try:
                os.remove(path)
                gone += 1
                continue
            except Exception:
                pass                                          # open somewhere: next round
        keep[name] = t
    try:
        with open(book, "w", encoding="utf-8") as f:
            json.dump(keep, f)
    except Exception:
        pass
    if gone:
        log(f"retired: {gone} copies older than {RETIRED_DAYS} days deleted")


def retire(base):
    """A worse version of a song we now have a better one of: move it out of the way (kept in 'retired', not deleted)."""
    yt = yt_of(base)
    x = LIB.get(yt) if yt else None
    if not x or not x.get("file") or not os.path.exists(x["file"]):
        return False
    if (STATE.get("now") or {}).get("yt") == yt or any(e.get("yt") == yt for e in STATE.get("queue", [])):
        return False                                          # someone's about to sing it: leave it alone
    if yt in TRIES.get("_chosen", []):
        return False                                          # the owner picked this version by hand: it stays
    TRIES.setdefault("_retired", [])
    if yt not in TRIES["_retired"]:                           # never fetch this upload again by itself (it kept coming back:
        TRIES["_retired"].append(yt)                          # retired, picked again as the "next best", graded, retired...)
        try:
            with open(TRIES_FILE, "w", encoding="utf-8") as f:
                json.dump(TRIES, f)
        except Exception:
            pass
    dest = os.path.join(CFG["songs"], "retired")
    os.makedirs(dest, exist_ok=True)
    os.replace(x["file"], os.path.join(dest, os.path.basename(x["file"])))
    with LOCK:
        LIB.pop(yt, None)
        save_lib()
    log("retired the weaker version:", os.path.basename(x["file"]))
    return True


TWIN_TRIED = set()


def fill_twins():
    """Sing-alongs whose karaoke version isn't on the PC: get it quietly in the background (a few each time, only
    while nothing is playing), so the word finder can line the video up by its sound and copy its word-by-word fill."""
    while True:
        time.sleep(600)
        try:
            if STATE.get("now") or STATE.get("queue") or free_gb() < 5:
                continue
            got = 0
            for yt, v in list(LIB.items()):
                if got >= 3:
                    break
                if v.get("kind") != "video" or yt in TWIN_TRIED or not have(yt):
                    continue
                TWIN_TRIED.add(yt)
                name = song_name(v.get("title"))
                if not name or have_song(name, "karaoke"):
                    continue
                res = [r for r in search(name, "karaoke") if r.get("score", 0) >= 1 and not r.get("have") and r["yt"] not in TRIES.get("_retired", [])]
                if res:
                    r = res[0]
                    DL.want(r["yt"], r["title"], "karaoke", r.get("channel", ""), r.get("dur", 0), low=True)
                    log("twin: getting the karaoke version of", name)
                    got += 1
        except Exception as e:
            log("fill_twins:", e)


def free_gb():
    try:
        return shutil.disk_usage(CFG["songs"]).free / 1e9
    except Exception:
        return 99.0


def have_song(name, kind):
    k = norm(song_name(name))
    if not k:
        return False
    for y, v in lib_items():
        t = norm(song_name(v.get("title")))
        if len(t) < 2 or v.get("kind") != kind:               # (a title that boils down to nothing is "inside" every name: Dec 12,
            continue                                          #  one such upload made every song look like it had a karaoke version,
        if (k in t or t in k) and have(y):                    #  and none were fetched for weeks of batches)
            return True
    return False


def clean_track(track):
    """'I Had Some Help (Feat. Morgan Wallen)' / 'Rocky Mountain Low - feat. Koe Wetzel' -> the song's own name."""
    t = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", track)
    t = re.sub(r"\s+-\s+(feat|ft|with|from|remaster).*$", "", t, flags=re.I)
    return t.strip() or track


PREP_FILE = os.path.join(CFG["songs"], "prep_pending.json")


def prep(songs, resumed=False):
    """The ticker sends the songs people sing most (or a chart to test): fetch the karaoke version of each one we don't
    have yet, then the music videos, quietly (after guests' songs), so the word finder lines them up in the
    background and they're instant on the night. Stops when the disk gets low."""
    if PREP["running"]:
        return
    songs = songs[:450]                                        # (the ticker sends up to 450: lists, favorites, charts, artists' best-known)
    PREP.update(running=True, at=time.strftime("%Y-%m-%d %H:%M"), asked=len(songs), queued=0, done=0, now="", missed=[])
    if not resumed:                                            # kept on disk until the batch is through: a restart (an
        try:                                                   # update, a power cut) used to throw the rest of it away
            with open(PREP_FILE, "w", encoding="utf-8") as f:
                json.dump({"songs": songs, "at": time.time(), "tries": 0}, f)
        except OSError:
            pass
    try:
        for kind in ("karaoke", "video"):                      # every karaoke version first: they carry the words
            for sg in songs:
                try:                                           # (one song going wrong must never end the batch)
                    track = clean_track(str(sg.get("track") or "").strip())
                    artist = re.split(r",|&| feat\.? | ft\.? ", str(sg.get("artist") or ""))[0].strip()
                    PREP["now"] = f"{kind}: {track}"
                    if not track or have_song(track, kind):
                        PREP["done"] += 1
                        continue
                    if free_gb() < MIN_FREE_GB:
                        log(f"prep: stopped, only {free_gb():.1f} GB free")
                        PREP["missed"].append(f"(disk full) {kind}: {track}")
                        PREP["done"] += 1
                        continue
                    want = [w for w in norm(track).split() if len(w) > 1] or norm(track).split()
                    aw = {w for w in norm(artist).split() if len(w) > 2}
                    by_artist = lambda r: bool(aw & set(norm(r["title"] + " " + r.get("channel", "")).split()))
                    try:
                        res = [r for r in search(f"{artist} {track}".strip(), kind) if not r["have"]
                               and all(w.replace("'", "") in norm(r["title"]).replace("'", "") for w in want)     # the song itself, not just the same artist ("Summer of '69" is posted as "Summer Of 69")
                               and (r["score"] >= (6 if kind == "video" else 2) or (kind != "video" and r["score"] >= 0 and by_artist(r)))
                               and r.get("trusted", True) and r["yt"] not in TRIES.get("_retired", [])]
                    except Exception:
                        res = []
                    if res:
                        DL.want(res[0]["yt"], res[0]["title"], kind, res[0]["channel"], res[0]["dur"], low=True)
                        PREP["queued"] += 1
                    else:
                        PREP["missed"].append(f"{kind}: {artist} - {track}")
                    PREP["done"] += 1
                    time.sleep(3)                                  # go easy on YouTube
                except Exception as ex:
                    log("prep: skipped one song -", type(ex).__name__, ex)
                    PREP["done"] += 1
    finally:
        PREP.update(running=False, now="")
        log(f"prep: {PREP['queued']} downloads lined up from {PREP['asked']} songs, {len(PREP['missed'])} not found")
        try:
            os.remove(PREP_FILE)                               # through: nothing to pick back up
        except OSError:
            pass


def prep_resume():
    """A batch that a restart cut short starts again from the top, a minute and a half after the player is back:
    the songs already on the PC go by in no time, the rest (looked up or not, downloaded or only in line) get their
    turn. Given up after 3 tries or a day, so one bad batch can't go round for ever."""
    time.sleep(90)
    try:
        with open(PREP_FILE, encoding="utf-8") as f:
            d = json.load(f)
        songs = [x for x in d.get("songs") or [] if isinstance(x, dict)]
        tries = int(d.get("tries") or 0)
        if not songs or tries >= 3 or time.time() - float(d.get("at") or 0) > 86400:
            os.remove(PREP_FILE)
            return
        d["tries"] = tries + 1
        with open(PREP_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f)
    except (OSError, ValueError):
        return
    if not PREP["running"]:
        log("prep: picking the batch a restart cut short back up,", len(songs), "songs")
        prep(songs, resumed=True)


# ---------------- playing ----------------
def player_pos():
    p = STATE["player"]
    if p["id"] is None:
        return 0.0
    return p["pos"] + (0 if p["paused"] else max(0.0, time.time() - p["at"]))


def advance():
    """Pick the next song: the first one in line that's ready (a song still downloading waits its turn)."""
    with LOCK:
        was = STATE["now"]
        if was and not was.get("open_mic"):
            STATE["history"] = ([STATE["now"]] + STATE["history"])[:30]
        STATE["quiet_since"] = time.time()                     # (the open mic waits from here: see open_mic_next)
        STATE["open_mic_gap"] = 4.0 if was and was.get("open_mic") else float(CFG.get("open_mic_after", 45))
        ready = [e for e in STATE["queue"] if e["status"] == "ready"]
        nxt = next((e for e in ready if not needs_fix(e)), None) or (ready[0] if ready else None)   # songs being fixed let the others go first
        if nxt:
            STATE["queue"].remove(nxt)
            nxt["phase"], nxt["phase_at"], nxt["seek"] = "intro", time.time(), 0.0
        STATE["now"] = nxt
        STATE["player"].update(pos=0.0, paused=False, at=time.time(), id=None)
        STATE["seq"] += 1


def do_switch(e):
    """Swap the song that's on between its karaoke version and its music video, at the same spot."""
    alt = e.get("alt")
    if not alt:
        return False
    if not have(alt):
        e["switch_to"] = alt
        meta = e.get("alt_meta") or (LIB.get(alt, {}).get("title", e["song"]), "", 0)
        DL.want(alt, meta[0], e["alt_kind"], meta[1], meta[2])
        return True
    at = player_pos() if STATE["now"] is e else 0.0
    old_yt, old_kind = e["yt"], e["kind"]
    e["yt"], e["kind"], e["alt"], e["alt_kind"] = alt, e["alt_kind"], old_yt, old_kind
    e["title"] = LIB[alt]["title"]
    e.pop("switch_to", None)
    if STATE["now"] is e and e.get("phase") == "play":
        e["seek"] = at
        STATE["seq"] += 1
    return True


OPEN_MIC = "Open mic"


LYRIC_VID = re.compile(r"\blyrics?\b|\blyric video\b", re.I)


def open_mic_pick():
    """A sing-along for the open mic: on the PC, its words checked, not one of the last 60 played, never a version the
    owner turned down. None if there's nothing like that. (Call with LOCK held.)"""
    bad = set(TRIES.get("_wrong", [])) | set(TRIES.get("_no_sound", []))
    homeok = (TRAVEL.get("okmap") or (0, {}))[1] or {} if HOME else {}   # travelling: home's word finder checked them
    pool = [y for y, v in LIB.items() if v.get("kind") == "video" and (WORDS_OK["ok"].get(y) == 1 or homeok.get(y) == 1)
            and y not in bad and v.get("file") and os.path.exists(v["file"])]
    if OM.get("genres"):                                       # genres picked: only those (anything while there are too
        want = set(OM["genres"])                               # few of them to play: still being sorted, or a short list)
        mine = [y for y in pool if want & om_kinds(LIB[y], y)]
        if len(mine) >= FEW:
            pool = mine
    # music videos first: a lyric video has its own words printed on it (Andrew, Dec 13: "I'm a Song" had them)
    pool = [y for y in pool if not LYRIC_VID.search(LIB[y].get("title") or "")] or pool
    # never somebody else singing it or a concert take (Andrew, Dec 17: a fan upload of "Nine Ball", album picture,
    # shorter than the record, so the words drifted)
    pool = [y for y in pool if not (someone_else(LIB[y].get("title"), LIB[y].get("channel")) or not_the_record(LIB[y].get("title")))] or pool
    # one upload per song (Andrew, Dec 17: "why are we doubling songs?"): the owner's pick, else the artist's own
    # channel / label / VEVO, else the one with the most details. Recent plays are counted by song, not by upload.
    best = {}
    for y in pool:
        v = LIB[y]
        k = norm(song_name(v.get("title"))).replace(" ", "").replace("'", "") or y
        sc = (y in TRIES.get("_chosen", []), trusted_channel(v.get("title"), v.get("channel")), bool(v.get("channel")))
        if k not in best or sc > best[k][0]:
            best[k] = (sc, y)
    keyof = {}
    for y, v in LIB.items():
        keyof[y] = norm(song_name(v.get("title"))).replace(" ", "").replace("'", "") or y
    pool = [b[1] for b in best.values()]
    # not the ones just played. A short list (the basement's hits, a genre with few songs) comes round again sooner
    # instead of running out and playing something else: only its most recent two thirds are left out.
    played, seen = [], set()
    for y in STATE["open_mic_recent"][::-1] + [e.get("yt") for e in STATE["history"][:20]]:
        k = keyof.get(y)
        if k and k in best and k not in seen:
            seen.add(k)
            played.append(k)
    recent = set(played[:min(60, len(pool) * 2 // 3)])
    pool = [y for y in pool if keyof.get(y) not in recent]
    if not pool:
        return None
    y = random.choice(pool)
    STATE["open_mic_recent"] = (STATE["open_mic_recent"] + [y])[-60:]
    e = new_entry(OPEN_MIC, y, LIB[y].get("title") or y, "video", LIB[y].get("channel", ""), LIB[y].get("dur", 0))
    e.update(open_mic=True, phase="play", phase_at=time.time(), seek=0.0)
    return e


def watchdog():
    """Starts the next song when nothing's on; moves past the 'up next' card; skips a song that won't play.
    Nobody in line for a while: the open mic (sing-alongs with their words, anyone can grab a mic); a singer's song
    that's ready ends it at once."""
    while True:
        time.sleep(0.5)
        try:
            with LOCK:
                now = STATE["now"]
                if now is None:
                    if any(e["status"] == "ready" for e in STATE["queue"]):
                        advance()
                    elif (time.time() - STATE["quiet_since"] >= (min(STATE["open_mic_gap"], 5.0) if trivia_bg() else STATE["open_mic_gap"])
                          and ((OM.get("on", True) and time.time() - STATE.get("ticker_asked", 0) < 30)   # only on karaoke (Spotify jukebox: the PC stays quiet)
                               or trivia_bg())):                  # or behind trivia (Andrew, Dec 24), even with the open mic off
                        e = open_mic_pick()
                        if e:
                            STATE["now"] = e
                            STATE["player"].update(pos=0.0, paused=False, at=time.time(), id=None)
                            STATE["seq"] += 1
                            log("open mic:", e["title"])
                        else:
                            STATE["quiet_since"] = time.time()          # nothing to play: look again in a while
                    continue
                if now.get("open_mic"):
                    # someone picked a song: theirs, once it is downloaded AND its words are lined up (Andrew, Dec 14:
                    # it switched as soon as the file was in and then sat on "Lining up the words" for minutes; the
                    # open mic keeps playing meanwhile, then only the short countdown). Words taking longer than
                    # words_wait after the download: it goes anyway, and waits on its card as before.
                    t = time.time()
                    for e in STATE["queue"]:
                        if e["status"] == "ready":
                            e.setdefault("ready_seen", t)
                        else:
                            e.pop("ready_seen", None)
                    go = any(e["status"] == "ready" and (not words_pending(e) or t - e["ready_seen"] > float(CFG["words_wait"]))
                             for e in STATE["queue"])
                    if go or t - STATE.get("ticker_asked", 0) > 60:
                        advance()
                    elif now.get("phase") == "play" and STATE["player"]["id"] != now["id"] and time.time() - now["phase_at"] > 25:
                        advance()                                  # the TV didn't start it: another one
                    continue
                if now.get("phase") == "intro" and time.time() - now["phase_at"] >= float(CFG["intro_secs"]):
                    waited = time.time() - now["phase_at"] - float(CFG["intro_secs"])
                    fixing = needs_fix(now)
                    cap = float(CFG["fix_wait"] if fixing else CFG["words_wait"])
                    if fixing and waited >= 8:                 # someone else's song is ready now: it goes first, this one keeps cooking
                        other = next((e for e in STATE["queue"] if e["status"] == "ready" and not needs_fix(e)), None)
                        if other:
                            now["wait_words"] = False
                            now.pop("phase", None)
                            STATE["queue"].insert(0, now)
                            STATE["now"] = None
                            advance()
                            continue
                    if fixing and waited >= cap:
                        now["no_fix"] = True                   # took too long: it plays as it is, and isn't held again
                    if words_pending(now) and waited < cap:   # no words yet: hold the song a bit
                        now["wait_cap"], now["fixing"] = cap, fixing
                        if not now.get("wait_words"):
                            now["wait_words"] = True
                            now["wait_from"] = time.time()
                            now["wait_est"] = words_eta(now)
                            STATE["seq"] += 1
                        continue
                    now["phase"], now["wait_words"] = "play", False
                    now["phase_at"] = time.time() - float(CFG["intro_secs"])   # the "TV never started" check counts from now
                    STATE["seq"] += 1
                if now.get("phase") == "play" and STATE["player"]["id"] != now["id"] and time.time() - now["phase_at"] > float(CFG["intro_secs"]) + 25:
                    log("TV never started", now["title"], "- skipping")
                    advance()
        except Exception as ex:
            log("watchdog:", ex)



# ---- Wi-Fi from the phone: Karaoke Go at a new house (Andrew, Dec 16 2026: "If I turn on karaoke go and has no wifi
# can you make it so I can find new network and add password?"). The plan he said yes to: Karaoke Go knows his iPhone
# hotspot (joined once), joins it by itself anywhere, and from the admin page's 📶 Wi-Fi card he picks the house's
# Wi-Fi and types its password. Windows' own `netsh wlan` does the work. The password goes phone -> the stand-in
# (admin PIN) -> here (127.0.0.1 only) -> a Windows Wi-Fi profile; it is never logged or kept anywhere else.
WIFI = {"nets": [], "scan_at": 0.0, "last": None, "busy": False, "net": {"online": True, "ssid": ""}, "net_at": 0.0}
WIFI_LOCK = threading.Lock()


def wifi_cmd(args, timeout=20):
    """netsh wlan <args> -> (exit code, text). Swapped out by the tests."""
    r = subprocess.run(["netsh", "wlan"] + list(args), capture_output=True, text=True,
                       encoding="oem" if os.name == "nt" else "utf-8", errors="replace", timeout=timeout,
                       creationflags=HIDE)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _kv(line):
    """'    SSID                   : Bob's Wi-Fi' -> ('ssid', "Bob's Wi-Fi")."""
    k, _, v = line.partition(":")
    return k.strip().lower(), v.strip()


def wifi_now():
    """{"card": has a Wi-Fi card, "connected", "ssid", "signal"} from `netsh wlan show interfaces`."""
    code, out = wifi_cmd(["show", "interfaces"])
    st = {"card": False, "connected": False, "ssid": "", "signal": None}
    for line in out.splitlines():
        if ":" not in line:
            continue
        k, v = _kv(line)
        if k == "name":
            st["card"] = True
        elif k == "state":
            st["connected"] = v.lower() == "connected"
        elif k == "ssid":
            st["ssid"] = v
        elif k == "signal":
            st["signal"] = int(re.sub(r"\D", "", v) or 0)
    if not st["connected"]:
        st["ssid"] = ""
    return st


def wifi_known():
    """Wi-Fi networks Windows already has a password for."""
    code, out = wifi_cmd(["show", "profiles"])
    return [_kv(l)[1] for l in out.splitlines() if ":" in l and "profile" in _kv(l)[0] and _kv(l)[1]]


def wifi_scan():
    """Nearby networks, strongest first: [{"ssid", "signal", "auth", "open"}]. Windows refreshes its own list about
    once a minute; this reads that list."""
    code, out = wifi_cmd(["show", "networks", "mode=bssid"])
    nets, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"^SSID \d+ : ?(.*)$", line.strip())
        if m:
            cur = {"ssid": m.group(1).strip(), "signal": 0, "auth": ""}
            if cur["ssid"]:
                old = nets.get(cur["ssid"])
                nets[cur["ssid"]] = old or cur
                cur = nets[cur["ssid"]]
            continue
        if cur is None or ":" not in line:
            continue
        k, v = _kv(line)
        if k == "authentication":
            cur["auth"] = v
        elif k == "signal":
            cur["signal"] = max(cur["signal"], int(re.sub(r"\D", "", v) or 0))
    out = []
    for n in nets.values():
        n["open"] = n["auth"].lower() == "open"
        out.append(n)
    out.sort(key=lambda n: -n["signal"])
    return out


def online_now():
    """Does this PC have a network at all (Wi-Fi or a cable)? An address that isn't this PC's own, a Windows
    "no network" address (169.254) or Tailscale's (100.64-127) means yes."""
    ips = set()
    try:
        for fam, _, _, _, addr in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(addr[0])
    except OSError:
        pass
    def real(ip):
        a = [int(x) for x in ip.split(".")]
        return not (a[0] == 127 or a[:2] == [169, 254] or (a[0] == 100 and 64 <= a[1] <= 127))
    return any(real(ip) for ip in ips)


def wifi_tv():
    """For the TV (a travelling player only): {"online", "ssid"}, looked at every 10 s at most."""
    if not HOME or os.name != "nt":
        return None
    if time.time() - WIFI["net_at"] > 10 and not WIFI["busy"]:
        WIFI["net_at"] = time.time()
        def look():
            try:
                now = wifi_now()
                WIFI["net"] = {"online": online_now() or now["connected"], "ssid": now["ssid"]}
            except Exception:
                pass
        threading.Thread(target=look, daemon=True).start()
    return dict(WIFI["net"], busy=WIFI["busy"])


def wifi_view(scan=False):
    if os.name != "nt" and wifi_cmd is _REAL_WIFI_CMD:
        return {"ok": False, "error": "The Wi-Fi controls only work on the Windows PC."}
    try:
        now = wifi_now()
        if scan or time.time() - WIFI["scan_at"] > 20:
            WIFI["nets"], WIFI["scan_at"] = wifi_scan(), time.time()
        known = set(wifi_known())
        nets = [dict(n, known=n["ssid"] in known, on=n["ssid"] == now["ssid"]) for n in WIFI["nets"]]
        return {"ok": True, "now": now, "nets": nets, "last": WIFI["last"], "busy": WIFI["busy"]}
    except Exception as e:
        return {"ok": False, "error": ("Couldn't read the Wi-Fi: " + str(e))[:140]}


def _xml(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&apos;"))


def wifi_profile(ssid, password, auth):
    """A Windows Wi-Fi profile (the same thing Windows writes when you join by hand), set to join by itself."""
    a = (auth or "").lower()
    if a == "open":
        sec = "<authEncryption><authentication>open</authentication><encryption>none</encryption>" \
              "<useOneX>false</useOneX></authEncryption>"
    else:
        kind = "WPA3SAE" if "wpa3" in a and "wpa2" not in a else "WPA2PSK"
        sec = ("<authEncryption><authentication>%s</authentication><encryption>AES</encryption><useOneX>false</useOneX>"
               "</authEncryption><sharedKey><keyType>passPhrase</keyType><protected>false</protected>"
               "<keyMaterial>%s</keyMaterial></sharedKey>") % (kind, _xml(password))
    return ('<?xml version="1.0"?><WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">'
            "<name>%s</name><SSIDConfig><SSID><hex>%s</hex><name>%s</name></SSID></SSIDConfig>"
            "<connectionType>ESS</connectionType><connectionMode>auto</connectionMode>"
            "<MSM><security>%s</security></MSM></WLANProfile>") % (_xml(ssid), ssid.encode("utf-8").hex().upper(),
                                                                   _xml(ssid), sec)


def wifi_join(j):
    """POST /api/wifi {"join": ssid, "password"}: answer at once, then switch a moment later (the phone asking is
    usually on the network being left). Wrong password or no answer in 30 s: the new profile is removed and the
    PC goes back to the network it was on, so the phone can read what happened in "last"."""
    ssid = str(j.get("join") or "").strip()
    pw = str(j.get("password") or "")
    if not ssid or len(ssid) > 32:
        return {"ok": False, "error": "Pick a network first."}
    net = next((n for n in WIFI["nets"] if n["ssid"] == ssid), {"auth": ""})
    known = ssid in wifi_known()
    if not net.get("open") and not known and not 8 <= len(pw) <= 63:
        return {"ok": False, "error": "Wi-Fi passwords are 8 to 63 characters."}
    if WIFI["busy"]:
        return {"ok": False, "error": "Already switching, give it a moment."}
    before = wifi_now()["ssid"]
    WIFI["busy"] = True
    WIFI["last"] = {"ssid": ssid, "ok": None, "msg": "Switching…", "at": time.time()}

    def go():
        added = False
        try:
            time.sleep(2)                                  # let the answer reach the phone first
            if pw or net.get("open"):
                path = os.path.join(HERE, "wifi-new.xml")
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(wifi_profile(ssid, pw, net.get("auth")))
                    code, out = wifi_cmd(["add", "profile", "filename=" + path, "user=all"])
                finally:
                    try:
                        os.remove(path)                    # (it holds the password)
                    except OSError:
                        pass
                if code != 0:
                    raise RuntimeError("Windows wouldn't save it: " + out.strip().splitlines()[-1][:100] if out.strip() else "no reason given")
                added = not known
            code, out = wifi_cmd(["connect", "name=" + ssid, "ssid=" + ssid])
            ok = False
            for _ in range(30):
                time.sleep(1)
                if wifi_now()["ssid"] == ssid and online_now():
                    ok = True
                    break
            if ok:
                WIFI["last"] = {"ssid": ssid, "ok": True, "msg": "On " + ssid + ".", "at": time.time()}
                log("wifi: joined '%s'" % ssid)
            else:
                if added:
                    wifi_cmd(["delete", "profile", "name=" + ssid])
                if before and before != ssid:
                    wifi_cmd(["connect", "name=" + before, "ssid=" + before])
                WIFI["last"] = {"ssid": ssid, "ok": False, "at": time.time(),
                                "msg": "Couldn't join " + ssid + ". Check the password and try again." +
                                       (" Back on " + before + "." if before and before != ssid else "")}
                log("wifi: couldn't join '%s' (back to '%s')" % (ssid, before))
        except Exception as e:
            WIFI["last"] = {"ssid": ssid, "ok": False, "msg": str(e)[:140], "at": time.time()}
            log("wifi: error joining '%s': %s" % (ssid, str(e)[:100]))
        finally:
            WIFI["busy"] = False
            WIFI["net_at"] = 0.0
    threading.Thread(target=go, daemon=True).start()
    return {"ok": True, "switching": ssid,
            "msg": "Switching to " + ssid + ". Join your phone to " + ssid + " too, then scan the code on the TV."}


_REAL_WIFI_CMD = wifi_cmd


def tv_state():
    """What the TV screen should show (it asks twice a second)."""
    with LOCK:
        now = STATE["now"]
        tl = timeline()
        nxt = [public(e, tl) for e in STATE["queue"][:5]]
        if now and now.get("open_mic") and nxt and STATE["queue"][0]["status"] == "ready":
            nxt[0]["words_wait"] = words_pending(STATE["queue"][0])   # (the TV's banner: "lining up the words")
        st = {"seq": STATE["seq"], "volume": STATE["volume"], "next": nxt, "cmd": STATE.get("cmd"),
              "now": None, "phase": "idle", "tune": tune_now()}
        if now:
            st["now"] = public(now)
            st["phase"] = now.get("phase", "intro")
            st["intro_left"] = max(0.0, float(CFG["intro_secs"]) - (time.time() - now.get("phase_at", 0)))
            st["intro_total"] = float(CFG["intro_secs"])
            st["wait_words"] = bool(now.get("wait_words"))
            if st["wait_words"]:                                 # countdown so everyone can see it's working, not stuck
                gone = time.time() - now.get("wait_from", time.time())
                top = float(now.get("wait_cap") or CFG["words_wait"])
                cap = top - gone                                    # the song starts anyway at this point
                est = float(now.get("wait_est") or 60)
                st["words_left"] = round(max(0.0, min(cap, est - gone)), 1)
                st["words_total"] = round(min(est, top), 1)
                st["fixing"] = bool(now.get("fixing"))
                st["start_anyway"] = round(max(0.0, cap), 1)
            st["src"] = "/media/" + urllib.parse.quote(os.path.relpath(entry_file(now) or "", CFG["songs"]).replace("\\", "/"))
            st["seek"] = now.get("seek", 0.0)
    st["trivia_bg"] = bool(trivia_bg() and st["now"] and st["now"].get("open_mic"))   # trivia over the open mic's video
    st["game"] = corner_tv()                               # the game in the corner: the page's cards step out from under it
    st["net"] = wifi_tv()                                  # Karaoke Go only: no network -> the TV says what to do
    return st


def now_playing():
    """PiKaraoke's /now_playing, so the ticker and the word finder work unchanged."""
    with LOCK:
        now = STATE["now"]
        if not now or now.get("phase") != "play":
            return {"now_playing": None, "now_playing_user": None, "now_playing_position": None, "is_paused": False,
                    "holding_file": (entry_file(now) or "") if now and now.get("wait_words") else "",
                    "up_next": STATE["queue"][0]["title"] if STATE["queue"] else None,
                    "next_user": STATE["queue"][0]["who"] if STATE["queue"] else None}
        p = STATE["player"]
        x = have(now["yt"]) or {}
        return {"now_playing": now["title"], "now_playing_user": now["who"], "now_playing_url": now["id"] + ":" + now["yt"],
                "now_playing_duration": p.get("dur") or x.get("dur") or now.get("dur"),
                "now_playing_position": round(player_pos(), 2) if p["id"] == now["id"] else 0.0,
                "is_paused": bool(p["paused"]), "kind": now["kind"], "alt_ready": bool(now.get("alt") and have(now["alt"])),
                "switching": bool(now.get("switch_to")), "file": x.get("file", ""), "id": now["id"],
                "open_mic": bool(now.get("open_mic"))}               # (the ticker shows its words but doesn't count it as sung)


def get_queue():
    with LOCK:
        tl = timeline()
        out = []
        for e in STATE["queue"]:
            r_, w_, s_ = tl.get(e["id"], (None, None, None))
            x = have(e["yt"]) or {}
            out.append({"title": e["title"], "user": e["who"], "file": entry_file(e) or "", "id": e["id"], "kind": e["kind"],
                        "status": e["status"], "progress": round(e.get("progress", 0)), "song": e["song"],
                        "dur": int(x.get("dur") or e.get("dur") or 0), "ready_in": secs(r_), "words_in": secs(w_), "starts_in": secs(s_)})
        return out


# ---------------- "wrong version": the owner picks another upload of a song in line ----------------
# The automatic pick is right most of the time. When it isn't, the owner taps "wrong version" in the app, gets the other
# uploads of that song, and taps the right one. That one takes the song's place in line and is remembered ("_chosen":
# first in every later search); the one it replaces is never offered again ("_wrong", and "_retired" so nothing fetches it).
def silent(path):
    """Is this song file's sound silence (or is there no sound at all)? ffmpeg's loudness meter over the first four
    minutes, sound only: a few seconds. Can't tell (ffmpeg missing, an error): False, so nothing is thrown away."""
    try:
        r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-t", "240", "-i", path, "-vn", "-af", "volumedetect",
                            "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=180, creationflags=HIDE)
    except Exception:
        return False
    err = r.stderr or ""
    if "Duration:" not in err:
        return False                                          # ffmpeg couldn't read it at all: not our call
    if not re.search(r"Stream #\S+.*Audio:", err):
        return True                                           # no sound track
    m = re.search(r"max_volume:\s*(-inf|-?[\d.]+) dB", err)
    return bool(m) and (m.group(1) == "-inf" or float(m.group(1)) <= -70)


def no_sound_mark(yt):
    """Never offer, fetch or pick this upload again. (Call with LOCK held.)"""
    for key in ("_wrong", "_retired", "_no_sound"):
        lst = TRIES.get(key, [])
        if yt not in lst:
            TRIES[key] = lst + [yt]
    TRIES["_chosen"] = [y for y in TRIES.get("_chosen", []) if y != yt]
    save_tries()


SOUND_LATER = set()


# ---------------- genres (for the open mic) ----------------
# Andrew, Dec 13: "add a random or select genre of music for karaoke, when nothing else is playing". Each song's
# genre is looked up once on Apple's free music search (no account) and kept in the library ("genre"; "genre_raw"
# is Apple's own word, "year" the release year). The open mic then plays any genre (random), or only the ones
# picked ("like today's country, rock, rap: random or select multiple").
GENRES = {"basement": "Basement hits", "taylor": "Taylor Swift", "newcountry": "Today's country", "country": "Country", "rock": "Rock", "hiphop": "Rap",
          "pop": "Pop", "rnb": "R&B"}
FEW = 5                                                        # fewer songs than this in the picked genres: play anything instead
NEW_SINCE = 2019                                               # "today's country": country songs from this year on
_GENRE_OF = [("country", r"country|americana|honky|bluegrass|cowboy"),
             ("hiphop", r"hip.?hop|rap|trap"),
             ("rnb", r"r&b|soul|funk|motown|blues"),
             ("rock", r"rock|metal|alternative|punk|grunge|indie|emo"),
             ("pop", r"pop|dance|electronic|singer.?songwriter|adult contemporary|soundtrack|vocal|disco")]
OM_FILE = os.path.join(CFG["songs"], "open_mic.json")
OM = {"on": bool(CFG.get("open_mic", True)), "genres": [],        # no genres picked = any (random)
      "hits": [], "trivia_video": False}                        # trivia_video: music videos play behind trivia on this TV                                               # the songs played most in the basement, sent by the ticker
try:
    with open(OM_FILE, encoding="utf-8") as f:
        OM.update({k: v for k, v in json.load(f).items() if k in ("on", "genres", "hits", "trivia_video")})
except Exception:
    pass


def genre_bucket(raw):
    r = (raw or "").lower()
    return next((k for k, pat in _GENRE_OF if re.search(pat, r)), "other") if r else ""


_hk = lambda t: norm(re.sub(r"['\u2019\u2018`\u00b4]", "", t or ""))     # "Don't" / "Don\u2019t" / "Dont" all match
_HITS = {"at": None, "ids": set(), "ver": 0}                  # ver goes up when the ticker sends a different list


def hit_ids():
    """The songs on the PC that are "Basement hits": the ticker sends the songs played most in the basement (the
    count behind its Basement Top 10: karaoke, sing-alongs and the jukebox), and each one is found in the library by
    its name and artist. Worked out again when that list or the library changes. (Call with LOCK held.)"""
    at = (len(LIB), _HITS["ver"], int(time.time() // 600))    # ...and looked at afresh every 10 minutes anyway
    if _HITS["at"] == at:
        return _HITS["ids"]
    keys = []
    for h in OM.get("hits") or []:
        t = _hk(clean_track(str(h.get("track") or "")))
        a = _hk(re.split(r"[;,&]|\bfeat\b|\bft\b|\band\b", str(h.get("artist") or ""), flags=re.I)[0])
        if len(t) >= 2:
            keys.append((t, a))
    ids = set()
    for y, v in LIB.items():
        name = song_name(v.get("title") or "")
        parts = [_hk(x) for x in re.split(r"\s+[-\u2013\u2014]\s+", name)]
        hay = " " + _hk(name) + " "
        who = hay + "| " + _hk(v.get("channel") or "") + " "
        tight = who.replace(" ", "")
        for t, a in keys:
            if a:                                              # the song's name in the title, the artist in the title or the channel
                if (" " + t + " ") in hay and ((" " + a + " ") in who or (len(a) >= 4 and a.replace(" ", "") in tight)):
                    ids.add(y)
                    break
            elif t in parts:                                   # no artist known: the name has to be one whole side of "A - B"
                ids.add(y)
                break
    _HITS["at"], _HITS["ids"] = at, ids
    return ids


TAYLOR = re.compile(r"taylor\s*swift", re.I)


def om_kinds(v, y=None):
    """The open-mic choices a library song counts for: its genre, plus "newcountry" for recent country and "basement"
    for a song that gets played a lot here."""
    g = v.get("genre") or ""
    k = {g} if g in GENRES else set()
    if g == "country" and int(v.get("year") or 0) >= NEW_SINCE:
        k.add("newcountry")
    if y is not None and y in hit_ids():
        k.add("basement")
    if TAYLOR.search(v.get("title") or "") or TAYLOR.search(v.get("channel") or ""):
        k.add("taylor")                                        # (Andrew, Dec 14: every Taylor Swift song is being loaded)
    return k


def om_save():
    try:
        with open(OM_FILE, "w", encoding="utf-8") as f:
            json.dump(OM, f)
    except OSError:
        pass


def om_view():
    with LOCK:
        n = {}
        known = 0
        want, mine = set(OM["genres"]), 0
        bad = set(TRIES.get("_wrong", [])) | set(TRIES.get("_no_sound", []))
        for y, v in LIB.items():
            if v.get("kind") == "video" and v.get("file") and os.path.exists(v["file"]):
                if v.get("genre") is not None:
                    known += 1
                if WORDS_OK["ok"].get(y) != 1 or y in bad:      # the numbers on the buttons: songs the open mic can
                    continue                                  # really play (on the PC, words checked)
                kinds = om_kinds(v, y)
                for k in kinds:
                    n[k] = n.get(k, 0) + 1
                if want & kinds:
                    mine += 1
        total = sum(1 for v in LIB.values() if v.get("kind") == "video")
    return {"on": OM["on"], "trivia_video": bool(OM.get("trivia_video")), "trivia_on": TRIV["on"], "picked": OM["genres"], "genres": [{"k": k, "name": nm, "songs": n.get(k, 0)} for k, nm in GENRES.items()],
            "looked_up": known, "total": total, "hits": len(OM.get("hits") or []),
            "few": bool(want) and mine < FEW}                   # too few to play yet: the open mic plays anything


def genre_loop():
    """Look up the genre of every song on the PC, one every 4 seconds (Apple's search allows about 20 a minute)."""
    time.sleep(90)
    done = 0
    while True:
        try:
            with LOCK:
                todo = [(y, v.get("title") or "", v.get("channel") or "") for y, v in LIB.items()
                        if "genre" not in v and v.get("kind") in ("video", "karaoke")
                        and (v.get("channel") or v.get("mend"))]   # (a rebuilt song: once its real title and channel are back)
                todo.sort(key=lambda t: 0 if LIB[t[0]].get("kind") == "video" else 1)   # sing-alongs first (the open mic plays those)
            if not todo:
                if done:
                    save_lib(); done = 0
                time.sleep(600)
                continue
            y, title, ch = todo[0]
            name = song_name(title) or title
            if " - " not in name and ch:
                name = re.sub(r"(?i)vevo$|\s*-\s*topic$|official", "", ch).strip() + " " + name
            q = urllib.parse.urlencode({"term": re.sub(r"[\(\[].*?[\)\]]|\bfeat\..*$|\bft\..*$", "", name)[:100],
                                        "entity": "song", "limit": 1, "country": "US"})
            try:
                with DIRECT.open(urllib.request.Request("https://itunes.apple.com/search?" + q,
                                                        headers={"User-Agent": "barkaoke"}), timeout=15) as r:
                    res = (json.loads(r.read() or b"{}").get("results") or [{}])[0]
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    time.sleep(120)
                    continue
                res = {}
            raw = res.get("primaryGenreName") or ""
            with LOCK:
                if y in LIB:
                    LIB[y]["genre"] = genre_bucket(raw) or "other"
                    LIB[y]["genre_raw"] = raw
                    if (res.get("releaseDate") or "")[:4].isdigit():
                        LIB[y]["year"] = int(res["releaseDate"][:4])
            done += 1
            if done >= 25:
                save_lib(); done = 0
            time.sleep(4)
        except Exception as e:
            log("genre lookup:", e)
            time.sleep(60)


# ---------------- this PC's own sound: which output it comes out of, and how loud ----------------
# Andrew, Dec 14 (for Karaoke Go): "sometimes it will be playing from the 3.5 audio jack and sometimes it'll be HDMI
# so I don't want to be restricted ... I can turn up the volume of the PC. I can turn it down." Windows' own sound
# controls, through pycaw (pip; apply.ps1 installs it): the list of outputs that are plugged in, which one is the
# default, switching the default (the TV page's sound follows it by itself), and the PC's master volume.
AUDIO_LOCK = threading.Lock()


def audio_kind(name):
    """What an output is, from Windows' name for it: "hdmi" (the TV), "jack" (3.5 mm / the PC's own speakers),
    "bt", "usb" or "" (something else)."""
    n = (name or "").lower()
    if re.search(r"hdmi|display audio|displayport|nvidia high def|amd high def|\btv\b|monitor", n):
        return "hdmi"
    if re.search(r"bluetooth|hands-free", n):
        return "bt"
    if re.search(r"usb", n):
        return "usb"
    if "intel sst" in n or "smart sound" in n:                # small Atom PCs (Karaoke Go): one output that can be the
        return ""                                              # jack or HDMI, Windows doesn't say which (Dec 14)
    if re.search(r"speaker|headphone|headset|realtek|conexant|line out|analog|high definition audio", n):
        return "jack"
    return ""


def audio_do(fn):
    """Run fn(AudioUtilities, EDataFlow, DEVICE_STATE, ERole) with Windows' sound system open on this thread."""
    if os.name != "nt":
        raise RuntimeError("Only on the Windows karaoke PC")
    try:
        import comtypes
        from pycaw.utils import AudioUtilities
        from pycaw.constants import EDataFlow, DEVICE_STATE, ERole
    except Exception:
        raise RuntimeError("The sound controls aren't on this PC yet. They install with its next update (press Update Karaoke)")
    with AUDIO_LOCK:
        comtypes.CoInitialize()
        try:
            return fn(AudioUtilities, EDataFlow, DEVICE_STATE, ERole)
        finally:
            comtypes.CoUninitialize()


AUDIO_FIX = {}


def audio_view():
    """{"ok", "devices": [{"id", "name", "kind", "on"}], "volume": 0-100 or None, "muted"} ("on" = sound goes there now)."""
    def go(AU, EDataFlow, DEVICE_STATE, ERole):
        cur = AU.GetSpeakers()
        cur_id = cur.id if cur else ""
        devs = []
        # plugged in, and also the ones Windows knows but says are unplugged (shown greyed, so it's clear an HDMI
        # output exists but Windows doesn't see a TV on it: Andrew, Dec 14, Karaoke Go only showed the jack)
        for d in AU.GetAllDevices(EDataFlow.eRender.value, DEVICE_STATE.ACTIVE.value | DEVICE_STATE.UNPLUGGED.value):
            name = str(d.FriendlyName or "Sound output")
            st = getattr(d, "state", None)
            plugged = getattr(st, "value", st) in (None, 1) or "active" in str(st).lower()
            devs.append({"id": d.id, "name": name, "kind": audio_kind(name), "on": d.id == cur_id, "plugged": bool(plugged)})
        devs.sort(key=lambda x: not x["plugged"])
        vol = muted = None
        chans = None
        if cur:
            ev = cur.EndpointVolume
            vol, muted = int(round(ev.GetMasterVolumeLevelScalar() * 100)), bool(ev.GetMute())
            # left / right balance (Andrew, Dec 16 11:20 pm: only one speaker played from the PC's 3.5 mm into the
            # mixer, other cords the same): a balance set off to one side is put back to even here
            try:
                n = int(ev.GetChannelCount())
                chans = [int(round(ev.GetChannelVolumeLevelScalar(i) * 100)) for i in range(n)]
                if n >= 2 and max(chans) - min(chans) > 2:
                    for i in range(n):
                        ev.SetChannelVolumeLevelScalar(i, 1.0, None)
                    log("sound: the balance was", chans, "- put back to even")
                    chans = [int(round(ev.GetChannelVolumeLevelScalar(i) * 100)) for i in range(n)]
                    AUDIO_FIX["balance"] = time.strftime("%H:%M:%S")
            except Exception as e:
                chans = "?" + str(e)[:40]
        mono = None
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Multimedia\Audio") as k:
                mono = bool(winreg.QueryValueEx(k, "AccessibilityMonoMixState")[0])
        except Exception:
            pass
        return {"ok": True, "devices": devs, "volume": vol, "muted": muted, "channels": chans, "mono": mono,
                "balance_fixed": AUDIO_FIX.get("balance")}
    try:
        return audio_do(go)
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:200], "devices": [], "volume": None, "muted": None}


def audio_set(j):
    """{"device": id} = send the sound there; {"volume": 0-100} or {"step": +1/-1} = the PC's master volume;
    {"mute": true/false}. Answers like audio_view(), with "error" when a change didn't take."""
    def go(AU, EDataFlow, DEVICE_STATE, ERole):
        if j.get("device"):
            names = {d.id: str(d.FriendlyName or "") for d in AU.GetAllDevices(EDataFlow.eRender.value, DEVICE_STATE.ACTIVE.value)}
            if j["device"] not in names:
                raise ValueError("That output isn't plugged in right now")
            AU.SetDefaultDevice(j["device"], [ERole.eConsole, ERole.eMultimedia, ERole.eCommunications])
            log("sound output switched to", names[j["device"]])
        if "volume" in j or j.get("step") or "mute" in j:
            cur = AU.GetSpeakers()
            if not cur:
                raise ValueError("Windows has no sound output right now")
            ev = cur.EndpointVolume
            if "volume" in j or j.get("step"):
                v = float(j["volume"]) if "volume" in j else round(ev.GetMasterVolumeLevelScalar() * 100) + (1 if float(j["step"]) > 0 else -1)
                v = max(0.0, min(100.0, v))
                ev.SetMasterVolumeLevelScalar(v / 100.0, None)
                if v > 0 and "mute" not in j:
                    ev.SetMute(0, None)                          # turning it up un-mutes it
            if "mute" in j:
                ev.SetMute(1 if j["mute"] else 0, None)
    err = ""
    try:
        audio_do(go)
    except Exception as ex:
        err = str(ex)[:200]
    out = audio_view()
    if err:
        out["error"] = err
    return out


# ---------------- the sound tune: an equalizer on what the player plays ----------------
# Andrew, Dec 14 2026 (the small speaker under the TV broke up into static when the music was turned up): "Would
# adding a equalizer to the pc that could be adjusted help with all the speakers" ... "Can't you do this? ...
# figure out all the settings". So the TV page (tv.html, "the sound tune") runs every song's sound through four
# filters before it leaves the PC, and the settings below ride along with what the page asks for twice a second:
#   cut     the deep rumble under this many Hz is taken away, 24 dB an octave (0 = leave it). The basement's amp
#           is a small wall-plate one on a 12 V supply and its speakers can't play that low anyway: the rumble
#           only uses up the amp's power, and that is what makes it break up when it's loud.
#   bass    a shelf under 200 Hz, in dB (minus = less boom)
#   voice   a wide rise or dip around 2.5 kHz, where the words are understood
#   treble  a shelf above 6 kHz
# TUNE_BAR is what was worked out for the basement: cut at 80 Hz (the usual place for small speakers) and 3 dB
# less bass, nothing turned UP. A travelling player starts flat (off): nobody knows its speakers yet.
# It covers only what the PLAYER plays (karaoke, sing-alongs, the open mic). Not this PC's Spotify, not the mics
# (they go straight into the amp), not the TV's own sound. Changed with /api/audio: {"eq": {...}}.
TUNE_FILE = os.path.join(CFG["songs"], "sound_tune.json")
TUNE_BAR = {"cut": 80, "bass": -3.0, "voice": 0.0, "treble": 0.0}
TUNE_RANGE = {"cut": (40, 200), "bass": (-12.0, 6.0), "voice": (-12.0, 6.0), "treble": (-12.0, 6.0)}
TUNE = dict(TUNE_BAR, on=not HOME)


def tune_clean(j, base=None):
    """The settings in j that make sense, on top of base: numbers kept inside their range ("cut" 0 = no cut)."""
    out = dict(base or {})
    if "on" in j:
        out["on"] = bool(j["on"])
    for k, (lo, hi) in TUNE_RANGE.items():
        if k not in j:
            continue
        try:
            x = float(j[k])
        except (TypeError, ValueError):
            continue
        if x != x:                                               # not a number
            continue
        if k == "cut":
            out[k] = 0 if x < 1 else int(round(max(lo, min(hi, x))))
        else:
            out[k] = round(max(lo, min(hi, x)) * 2) / 2.0         # half-dB steps
    return out


try:
    with open(TUNE_FILE, encoding="utf-8") as f:
        TUNE = tune_clean(json.load(f), TUNE)
except Exception:
    pass


def tune_now():
    """What the TV page gets with every tick."""
    return {k: TUNE[k] for k in ("on", "cut", "bass", "voice", "treble")}


def tune_view():
    """For the phone app: the settings now, the worked-out ones ("bar"), whether they're the same ("tuned"), and
    what the TV page says it's doing with them ("tv": on / flat / off / wait (the browser hasn't let the sound
    engine start) / none (no sound engine in this browser) / err: ... / "" = no TV page open)."""
    with LOCK:
        p = STATE["player"]
        tv = str(p.get("tune") or "") if time.time() - float(p.get("at") or 0) < 5 else ""
    out = tune_now()
    out.update(bar=dict(TUNE_BAR), tuned=all(TUNE[k] == TUNE_BAR[k] for k in TUNE_BAR), tv=tv,
               trim=tune_trim(TUNE), range={k: list(v) for k, v in TUNE_RANGE.items()})
    return out


def tune_trim(t):
    """How many dB the page turns the whole thing down while the tune is on: 3 for the low cut (taking the bottom
    out of a song mastered right up to full level can push its peaks OVER full level, and that would be a new
    crackle), plus whatever the biggest boost is, so nothing is ever louder than the file."""
    if not t.get("on"):
        return 0.0
    return (3.0 if t.get("cut") else 0.0) + max(0.0, float(t.get("bass") or 0), float(t.get("voice") or 0), float(t.get("treble") or 0))


def tune_set(j):
    """{"on": true/false}, any of {"cut", "bass", "voice", "treble"}, or {"reset": true} = back to the worked-out
    settings, switched on. Saved, and the TV page follows within half a second."""
    global TUNE
    if not isinstance(j, dict):
        return
    new = tune_clean(j, dict(TUNE_BAR, on=True) if j.get("reset") else TUNE)
    if new != TUNE:
        TUNE = new
        log("sound tune:", json.dumps(tune_now()))
        try:
            with open(TUNE_FILE, "w", encoding="utf-8") as f:
                json.dump(TUNE, f)
        except OSError:
            pass


def file_secs(path):
    """How long a song file is, in seconds (ffmpeg reads it off the file's header). 0 = can't tell."""
    try:
        r = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30, creationflags=HIDE)
        m = re.search(r"Duration:\s*(\d+):(\d\d):(\d\d(?:\.\d+)?)", r.stderr or "")
        return int(round(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)))) if m else 0
    except Exception:
        return 0


def mend_loop():
    """Put back what a list rebuilt from the song files can't know (Dec 14: all 2,701 songs): how long each song is
    (read off the file) and the upload's real title and channel (YouTube's oEmbed page: one small request, no
    account, no yt-dlp). One song every two seconds or so, sing-alongs first, not while a guest's song is on. Each song is
    tried once ("mend") and marked "kept": it was on the PC before the rebuild, so the junk check leaves it alone."""
    time.sleep(30)
    done = 0
    while True:
        try:
            with LOCK:
                now = STATE.get("now")
                busy = bool((now and not now.get("open_mic")) or STATE.get("queue"))
                todo = [(y, v.get("file") or "", v.get("kind")) for y, v in LIB.items()
                        if not v.get("channel") and not v.get("mend") and v.get("file")]
                todo.sort(key=lambda t: 0 if t[2] == "video" else 1)
            if not todo:
                if done:
                    save_lib()
                    log("library: every rebuilt song has its details back")
                    done = 0
                time.sleep(900)
                continue
            if busy:
                time.sleep(30)
                continue
            y, path, _ = todo[0]
            title = channel = ""
            if re.fullmatch(r"[\w-]{11}", y):
                try:
                    q = urllib.parse.urlencode({"url": "https://www.youtube.com/watch?v=" + y, "format": "json"})
                    with DIRECT.open(urllib.request.Request("https://www.youtube.com/oembed?" + q,
                                                            headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
                        j = json.loads(r.read() or b"{}")
                    title, channel = str(j.get("title") or "").strip(), str(j.get("author_name") or "").strip()
                except urllib.error.HTTPError as e:
                    if e.code == 429 or e.code >= 500:           # asked to slow down, or YouTube's trouble: later
                        time.sleep(300)
                        continue
                    # 400/401/403/404: private, taken down or not embeddable: it stays as the file names it
                except Exception:
                    time.sleep(60)                               # no internet just now
                    continue
            secs = file_secs(path)
            with LOCK:
                v = LIB.get(y)
                if v:
                    if secs and not v.get("dur"):
                        v["dur"] = secs
                    if channel:
                        v["channel"] = channel
                    if title:
                        v["title"] = title
                    v["mend"] = 1
                    v["kept"] = 1
            done += 1
            if done % 40 == 0:
                save_lib()
            time.sleep(2)                                    # (gently: about two hours for the whole list)
        except Exception as e:
            log("mend:", type(e).__name__, e)
            time.sleep(60)


def sound_check_loop():
    """Go through the songs already on the PC once, one every few seconds while nobody's singing, and take out any
    that have no sound. Each one checked is remembered (`_sound_ok`)."""
    time.sleep(240)
    while True:
        try:
            with LOCK:
                busy = bool(STATE.get("now") or STATE.get("queue"))
                ok = set(TRIES.get("_sound_ok", []))
                todo = [(y, v) for y, v in LIB.items() if y not in ok and y not in SOUND_LATER and v.get("file") and os.path.exists(v["file"])]
            if busy or not todo:
                time.sleep(60 if busy else 900)
                continue
            y, v = todo[0]
            if silent(v["file"]):
                log("no sound in this upload, taking it out:", v.get("title"))
                with LOCK:
                    no_sound_mark(y)
                try:
                    moved = retire(v["file"])
                except OSError:
                    moved = False
                if not moved:                                     # (in use right now: it is marked, so nothing offers it;
                    SOUND_LATER.add(y)                            #  it is moved at the next start of the player)
                    log("no sound: couldn't move it yet:", v.get("title"))
            else:
                with LOCK:
                    TRIES["_sound_ok"] = TRIES.get("_sound_ok", []) + [y]
                    save_tries()
            time.sleep(3)
        except Exception as ex:
            log("sound check:", repr(ex)[:160])
            time.sleep(60)


def save_tries():
    try:
        with open(TRIES_FILE, "w", encoding="utf-8") as f:
            json.dump(TRIES, f)
    except Exception as ex:
        log("couldn't save tries.json:", ex)


def line_entry(eid):
    now = STATE["now"]
    return now if now and now["id"] == eid else next((e for e in STATE["queue"] if e["id"] == eid), None)


def alts(eid):
    """The other uploads of a song that's playing or in line, best first."""
    with LOCK:
        e = line_entry(eid)
        if not e:
            raise ValueError("That song isn't in line any more")
        song, kind, yt, title = e["song"], e["kind"], e["yt"], e["title"]
    res = [r for r in search(song, kind) if r["yt"] != yt and not r.get("other") and r["yt"] not in TRIES.get("_wrong", [])][:8]
    return {"song": song, "title": title, "kind": kind, "results": res}


def swap(eid, yt, title="", channel="", dur=0):
    """The owner says this song's upload is the wrong one and picked `yt` instead."""
    if not re.match(r"^[\w-]{6,20}$", yt or ""):
        raise ValueError("That's not a song I can get")
    with LOCK:
        e = line_entry(eid)
        if not e:
            raise ValueError("That song isn't in line any more")
        old, old_file, playing = e["yt"], entry_file(e), e is STATE["now"]
        if old == yt:
            raise ValueError("That's the version it already has")
        for key, add_, drop in (("_wrong", old, yt), ("_retired", old, yt), ("_chosen", yt, old)):
            lst = [y for y in TRIES.get(key, []) if y != drop]
            TRIES[key] = lst if add_ in lst else lst + [add_]
        save_tries()
        title = (title or (have(yt) or {}).get("title") or e["title"])[:160]
        if playing:                                           # stop the wrong one; the right one is next, as soon as it's here
            n = new_entry(e["who"], yt, title, e["kind"], channel, dur)
            STATE["queue"].insert(0, n)
            advance()
            e = n
        else:
            e.update(yt=yt, title=title, song=song_with_artist(title, channel), channel=channel, dur=dur, alt=None,
                     status="ready" if have(yt) else "getting", progress=0.0, err="")
        if yt in LIB:
            LIB[yt]["auto"] = False
            save_lib()
    DL.want(yt, title, e["kind"], channel, dur)
    threading.Thread(target=find_alt, args=(e,), daemon=True).start()
    log(f"wrong version: {old} out, {yt} in ({title})")
    try:
        if old_file:
            retire(old_file)                                  # out of the library (kept in 'retired', not deleted)
    except Exception as ex:                                   # (Windows won't move a file the TV still has open; purge_wrong() gets it later)
        log("wrong version: couldn't move the old file yet:", ex)
    return e


def control(what, val=None):
    with LOCK:
        if what == "skip":
            advance()
        elif what == "pause":
            STATE["cmd"] = {"n": STATE["seq"] + 1, "do": "toggle"}
            STATE["seq"] += 1
        elif what == "restart" and STATE["now"]:
            STATE["now"]["seek"] = 0.0
            STATE["now"]["restart_at"] = time.time()           # (asked for: not the TV starting it over by itself)
            STATE["player"]["top"] = 0.0
            STATE["seq"] += 1
        elif what == "volume":
            STATE["volume"] = max(0.0, min(1.0, float(val)))
            STATE["seq"] += 1
        elif what == "switch" and STATE["now"]:
            if not do_switch(STATE["now"]):
                raise ValueError("No other version found for this song")
        elif what == "remove":
            STATE["queue"] = [e for e in STATE["queue"] if e["id"] != val]
        elif what == "up":
            q = STATE["queue"]
            i = next((k for k, e in enumerate(q) if e["id"] == val), None)
            if i:
                q.insert(i - 1, q.pop(i))
        elif what == "switch_entry":
            e = next((e for e in STATE["queue"] if e["id"] == val), None)
            if e and e.get("alt"):
                do_switch(e)
                e["status"] = "ready" if have(e["yt"]) else "getting"
                if e["status"] == "getting":
                    DL.want(e["yt"], e["title"], e["kind"])


# ---------------- a travelling player ----------------
# A second, small PC (the old karaoke PC) that goes to a friend's house while this one stays home. Andrew, Dec 13,
# 2026: "pulls songs from karaoke pc". It has a file travel.json in C:\ProgramData\karaoke that names the PC at
# home:  {"home": "http://karaoke:5555"}  (reached over Tailscale, a private link between Andrew's own devices;
# nothing is opened on the router). TRAVEL.md has the whole picture.
#
# The traveller never analyzes a song. Every few seconds it tells home what is in ITS line. Home fetches what it
# doesn't have and gets the words ready exactly as it would for a guest at home; the traveller copies the finished
# video over, keeps it, and plays it on the same TV screen. Words are asked from home and kept beside the songs,
# so a song sung once still has its words when home can't be reached.
#   at home (always there, does nothing until a traveller calls):  remote_line, remote_files, /api/remote/...
#   on the traveller (only when "home" is set):  travel_loop, Downloader.from_home, travel_search, travel_words
#       and a small server on the word finder's port, because the TV screen and the phone pages ask that port
REMOTE = {"songs": {}, "seen": 0.0, "who": ""}                # at home: what a traveller has in its line
# ...and its last report, kept after it has gone quiet or been switched off (in a small file, so over a restart here
# too): /api/info "traveller_last". The live one ("traveller_diag") is only there while the traveller is calling.
TRAVELLER_LAST_FILE = os.path.join(HERE, "traveller-last.json")
TRAVELLER_LAST = {}
try:
    with open(TRAVELLER_LAST_FILE, encoding="utf-8") as f:
        TRAVELLER_LAST.update(json.load(f))
except Exception:
    pass


def traveller_keep(who, diag):
    """Remember a traveller's report (written to the file at most once a minute, or at once when its game history grew)."""
    try:
        now = time.time()
        hist = ((diag.get("corner") or {}).get("history") or [])[-1:]
        grew = hist != TRAVELLER_LAST.get("_tail")
        TRAVELLER_LAST.update(who=who, at=time.strftime("%b %d %H:%M:%S"), diag=diag, _tail=hist)
        if grew or now - TRAVELLER_LAST.get("_saved", 0) > 60:
            TRAVELLER_LAST["_saved"] = now
            with open(TRAVELLER_LAST_FILE + ".tmp", "w", encoding="utf-8") as fh:
                json.dump({k: v for k, v in TRAVELLER_LAST.items() if not k.startswith("_")}, fh)
            os.replace(TRAVELLER_LAST_FILE + ".tmp", TRAVELLER_LAST_FILE)
    except Exception:
        pass


def remote_line(j, ip=""):
    """At home: a travelling player says what is in its line. What it doesn't find here is fetched like a guest's
    own pick (ahead of background downloads). The answer says, for each song, whether the video is here yet and
    how its words are doing. The songs never go into THIS PC's line or onto its TV."""
    now, keep = time.time(), {}
    for x in (j.get("songs") if isinstance(j.get("songs"), list) else [])[:40]:
        yt = str((x or {}).get("yt") or "")
        if re.match(r"^[\w-]{6,20}$", yt):
            keep[yt] = {"title": str(x.get("title") or yt)[:200], "kind": "video" if x.get("kind") == "video" else "karaoke",
                        "channel": str(x.get("channel") or "")[:100], "dur": int(x.get("dur") or 0)}
    with LOCK:
        if not REMOTE["songs"] and keep:
            log("a travelling player is asking for songs:", str(j.get("who") or ip)[:40])
        REMOTE.update(songs=keep, seen=now, who=str(j.get("who") or ip)[:40], diag=dict(j.get("diag") or {}, seen_from=ip))
    if isinstance(j.get("diag"), dict) and j["diag"]:
        traveller_keep(REMOTE["who"], REMOTE["diag"])
    st, out = WF["st"] or {}, {}
    for yt, x in keep.items():
        h = have(yt)
        if h:
            base = os.path.basename(h["file"])
            out[yt] = {"have": True, "rel": os.path.relpath(h["file"], CFG["songs"]).replace("\\", "/"),
                       "size": os.path.getsize(h["file"]), "words": (st.get("files") or {}).get(base) or "",
                       "fixable": yt in (st.get("fixable") or ()), "ok": WORDS_OK["ok"].get(yt)}
            continue
        failed = now - DL_FAILED.get(yt, 0) < 600              # it just failed here: say so, don't hammer YouTube
        if not failed:
            DL.want(yt, x["title"], x["kind"], x["channel"], x["dur"])
        job = next((b for b in list(DL.jobs) if b["yt"] == yt), None)
        out[yt] = {"have": False, "progress": round(job["progress"]) if job else 0,
                   "err": "couldn't get this one from YouTube" if failed else ""}
    return {"songs": out, "wf_up": now - WF["at"] < 15, "version": pc_version(),
            "wf": {k: st.get(k) for k in ("avg", "avg_video", "avg_karaoke", "voice_secs", "busy_for")}}


def remote_files():
    """At home, for the word finder: the files a traveller has in its line right now. Their words are as urgent as
    those of a song in this PC's own line."""
    with LOCK:
        if time.time() - REMOTE["seen"] > 30:                 # it stopped calling: nothing of its is urgent any more
            return []
        return [h["file"] for h in (have(yt) for yt in REMOTE["songs"]) if h]


TRAVEL = {"at": 0.0, "ok": False, "songs": {}, "wf": {}, "want": {}, "err": "", "home_version": "",
          "words": {}, "ready": (0.0, None), "okmap": (0.0, {}), "omlist": (0.0, None), "bad_since": time.time()}   # bad_since: home quiet since then
TRAVEL_NOW = threading.Event()                                # a guest just picked something: tell home now, not in 4 s


def home_call(path, body=None, timeout=8):
    req = urllib.request.Request(HOME + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"content-type": "application/json", "User-Agent": "barkaoke-travel"})
    with DIRECT.open(req, timeout=timeout) as r:
        return json.loads(r.read() or b"null")


def travel_loop():
    """Travelling: every few seconds tell home what's in this player's line, and hear how each song is doing."""
    trimmed = 0.0
    while True:
        try:
            with LOCK:
                es = ([STATE["now"]] if STATE["now"] else []) + list(STATE["queue"])
                songs = {e["yt"]: {"yt": e["yt"], "title": e["title"], "kind": e["kind"], "channel": e.get("channel", ""),
                                   "dur": e.get("dur", 0)} for e in es if e.get("status") != "failed"}
                songs.update({k: dict(v) for k, v in TRAVEL["want"].items()})
                now = STATE["now"]
                if now and now.get("phase") == "play" and now["yt"] in LIB:
                    LIB[now["yt"]]["played"] = time.time()    # (what was sung longest ago makes room first)
            r = home_call("/api/remote/line", {"who": CFG.get("name") or socket.gethostname(), "songs": list(songs.values()),
                                               "diag": travel_diag()}) or {}
            if not TRAVEL["ok"]:
                log("home is answering:", HOME, "version", r.get("version"))
            if report_out():                                   # "words were off" reports that waited for the link home
                report_send()
            TRAVEL.update(at=time.time(), ok=True, songs=r.get("songs") or {}, wf=r.get("wf") or {}, err="",
                          home_version=str(r.get("version") or ""), bad_since=time.time() + 1e9)
        except Exception as ex:
            if TRAVEL["ok"] or not TRAVEL["err"]:
                log("home isn't answering:", HOME, repr(ex)[:120])
            TRAVEL.update(ok=False, err=repr(ex)[:120], bad_since=min(TRAVEL["bad_since"], time.time()))
        if time.time() - trimmed > 120:
            trimmed = time.time()
            try:
                travel_trim()
            except Exception as ex:
                log("making room failed:", repr(ex)[:120])
        TRAVEL_NOW.wait(4)
        TRAVEL_NOW.clear()


def travel_diag():
    """A short report for home, so a chat can see how Karaoke Go is doing from the bar PC (/api/info "traveller_diag")
    when it can't reach Karaoke Go itself (Dec 16: the game was heard while "muted" there, and nothing here could look)."""
    try:
        ips = sorted({a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)})
    except Exception:
        ips = []
    w = dict(CORNER_WIN)
    return {"version": pc_version(), "code": CODE_ID, "ips": ips, "songs_dir": CFG["songs"], "free_gb": round(free_gb(), 1),
            "c_free_gb": round(shutil.disk_usage(os.path.abspath(os.sep)).free / 1e9, 1), "songs_move": SONGS_MOVE,
            "corner": {"on": CORNER.get("on"), "sound": CORNER.get("sound"), "big": CORNER.get("big"),
                       "title": w.get("title"), "snd": w.get("snd"), "snd_err": w.get("snd_err"), "found": w.get("found"),
                       "pids": sorted(corner_pids())[:12], "site": CORNER.get("site"), "soft": corner_soft(),
                       "open": CORNER_P is not None and CORNER_P.poll() is None, "above": w.get("above"), "msg": CORNER_MSG[0],
                       "spot": CORNER.get("spot"), "size": CORNER.get("size"), "link": bool(CORNER.get("url")),
                       "screen": w.get("screen"), "laid_for": w.get("laid_for"), "dpi": w.get("dpi"), "px": w.get("px"),
                       "pic": w.get("pic"), "want": w.get("want"),
                       "win": w.get("win"), "fit": w.get("fit"), "history": list(CORNER_HIST)[-20:]},
            "pointer": pointer_view(),
            "gfx": dict(GFX)}


def open_mic_list():
    """Home: the sing-alongs the open mic plays here (words checked, one upload per song, the artist's own first),
    for a travelling player to copy a stock of (Andrew, Dec 23: the new Karaoke Go had no open mic)."""
    bad = set(TRIES.get("_wrong", [])) | set(TRIES.get("_no_sound", []))
    best = {}
    with LOCK:
        for y, v in LIB.items():
            if v.get("kind") != "video" or WORDS_OK["ok"].get(y) != 1 or y in bad or not v.get("file"):
                continue
            t = v.get("title") or ""
            if LYRIC_VID.search(t) or someone_else(t, v.get("channel")) or not_the_record(t):
                continue
            k = song_key(t) or y
            sc = (y in TRIES.get("_chosen", []), trusted_channel(t, v.get("channel")), bool(v.get("channel")))
            if k not in best or sc > best[k][0]:
                best[k] = (sc, {"yt": y, "title": t, "channel": v.get("channel", ""), "dur": v.get("dur", 0),
                                "genre": v.get("genre", "")})
    return [b[1] for b in best.values()]


OM_STOCK = int(CFG.get("open_mic_stock", 150))


def travel_stock():
    """Travelling: keep a stock of open-mic songs copied from home (OM_STOCK, a few at a time, quietly behind guests'
    picks), so the open mic plays from the first minute and keeps playing with no link home. Home's word checks
    come along (okmap), so open_mic_pick takes them."""
    while True:
        time.sleep(20)
        try:
            if not TRAVEL.get("ok"):
                continue
            travel_cached("okmap", "/api/remote/ok", 120)
            lst = travel_cached("omlist", "/api/remote/openmic", 3600) or []
            if not lst:                                       # home just restarted (its word checks not in yet): ask again soon
                TRAVEL["omlist"] = (0.0, None)
            with LOCK:
                have_now = sum(1 for y, v in LIB.items() if v.get("kind") == "video" and v.get("file") and os.path.exists(v["file"]))
                waiting = sum(1 for j in DL.jobs if j.get("low"))
            if have_now >= OM_STOCK or waiting >= 3 or not lst:
                continue
            todo = [x for x in lst if not have(x["yt"])]
            random.shuffle(todo)
            for x in todo[:3]:
                DL.want(x["yt"], x["title"], "video", x.get("channel", ""), x.get("dur", 0), low=True)
        except Exception as ex:
            log("open mic stock:", ex)


def travel_trim():
    """Travelling: the songs here are copies (home keeps every original). When the drive runs low, the copies sung
    longest ago go, never one that is playing or in line."""
    keep = float(CFG.get("keep_gb", 3))
    if free_gb() >= keep:
        return
    with LOCK:
        busy = {e["yt"] for e in ([STATE["now"]] if STATE["now"] else []) + STATE["queue"]} | set(TRAVEL["want"])
        old = sorted((v.get("played") or v.get("added") or 0, k) for k, v in LIB.items() if k not in busy and have(k))
    dropped = 0
    for _, yt in old:
        if free_gb() >= keep + 1:
            break
        with LOCK:
            x = LIB.pop(yt, None)
        try:
            os.remove(x["file"])
            dropped += 1
        except OSError:
            pass
    if dropped:
        save_lib()
        log(f"drive low: {dropped} copies sung longest ago dropped from this PC (home still has them), {free_gb():.1f} GB free now")


def travel_search(q, kind):
    """Travelling: a search is home's search (home's library first, then YouTube from home). None = home isn't
    answering."""
    try:
        res = (home_call("/api/search?q=" + urllib.parse.quote(q) + "&kind=" + kind, timeout=90) or {}).get("results") or []
    except Exception as ex:
        log("search: home isn't answering:", repr(ex)[:100])
        return None
    for r in res:
        r["home"] = bool(r.get("have"))                       # ready at home: only the copy is left to do
        r["have"] = bool(have(r.get("yt")))                   # here already: plays at once
        r["ready_in"] = 0 if r["have"] else int(r.get("ready_in") or 0) + 20
    return res


def travel_cached(key, path, secs):
    """Travelling: one of home's lists, asked at most every `secs` seconds. The last good one when home is quiet."""
    at, val = TRAVEL[key]
    if time.time() - at > secs:
        try:
            val = home_call(path, timeout=10)
        except Exception:
            pass
        TRAVEL[key] = (time.time(), val)
    return val


def travel_words(title):
    """Travelling: a song's words come from home and are kept on this PC beside the songs."""
    key = hashlib.sha1(title.encode("utf-8")).hexdigest()[:20]
    m = TRAVEL["words"].get(key)
    if m and time.time() < m[0]:
        return m[1]
    saved_at = os.path.join(CFG["songs"], "words", key + ".json")
    body = None
    try:
        body = home_call("/api/remote/words?title=" + urllib.parse.quote(title), timeout=6)
    except Exception:
        pass
    if isinstance(body, dict) and body.get("status") == "ready" and body.get("lines"):
        try:
            os.makedirs(os.path.dirname(saved_at), exist_ok=True)
            with open(saved_at + ".tmp", "w", encoding="utf-8") as f:
                json.dump(body, f)
            os.replace(saved_at + ".tmp", saved_at)
        except OSError:
            pass
        TRAVEL["words"][key] = (time.time() + 300, body)
        return body
    try:
        with open(saved_at, encoding="utf-8") as f:
            saved = json.load(f)
    except Exception:
        saved = None
    out = saved or (body if isinstance(body, dict) else {"status": "none"})
    TRAVEL["words"][key] = (time.time() + (60 if saved else 3), out)
    return out


# "Words were off" on a travelling player (PC version 186). The songs' words are made at home, so a report goes home:
# home's word finder puts the song on its list, redoes it (its voice timing on the arcade PC when that is on) and
# this PC picks the new words up as it does any words. Until 186 the button did nothing here. With no link home the
# report waits in a small file beside the songs and is sent when home answers again.
REPORT_OUT = {"rows": None}


def report_out_file():
    return os.path.join(CFG["songs"], "words", "reports-to-send.json")


def report_out(add=None, save=False):
    if REPORT_OUT["rows"] is None:
        try:
            with open(report_out_file(), encoding="utf-8") as f:
                REPORT_OUT["rows"] = [r for r in json.load(f) if isinstance(r, dict) and r.get("file")][-100:]
        except Exception:
            REPORT_OUT["rows"] = []
    if add and not any(r["file"] == add for r in REPORT_OUT["rows"]):
        REPORT_OUT["rows"].append({"file": add, "at": time.time()})
        save = True
    if save:
        try:
            os.makedirs(os.path.dirname(report_out_file()), exist_ok=True)
            with open(report_out_file() + ".tmp", "w", encoding="utf-8") as f:
                json.dump(REPORT_OUT["rows"], f)
            os.replace(report_out_file() + ".tmp", report_out_file())
        except OSError:
            pass
    return REPORT_OUT["rows"]


def report_send():
    """Send the waiting reports home. A song home doesn't know is dropped (it can't be redone there)."""
    rows, sent = report_out(), 0
    had = len(rows)
    for r in list(rows):
        try:
            got = home_call("/api/remote/redo?file=%s&from=%s" % (urllib.parse.quote(r["file"]), urllib.parse.quote(travel_name())), timeout=8) or {}
        except Exception:
            break                                              # home isn't answering: they wait
        if got.get("why"):
            break                                              # home is, its word finder isn't: they wait too
        rows.remove(r)                                         # (a song home's word finder doesn't know can't be redone: dropped)
        sent += bool(got.get("ok"))
    if len(rows) != had:
        report_out(save=True)
    if sent:
        TRAVEL["words"].clear()                                # the songs' words are asked from home again (the new ones, once they are ready)
    return sent


def travel_redo(base):
    if not base:
        return {"ok": False, "travel": True}
    report_out(add=base)
    sent = 0
    try:
        sent = report_send()
    except Exception as ex:
        log("sending a words-were-off report home failed:", repr(ex)[:100])
    left = len(report_out())
    return {"ok": True, "travel": True, "sent": bool(sent), "waiting": left}


def travel_reports(query=""):
    """Home's list of reported songs (and a person's word on one, passed on), for this PC's admin page."""
    try:
        got = home_call("/api/remote/reports" + (("?" + query) if query else ""), timeout=8) or {}
    except Exception:
        got = {"rows": [], "open": 0, "needs_you": 0, "home": False}
    if isinstance(got, dict):
        got["travel"], got["waiting"] = True, len(report_out())
    return got


def travel_status():
    """Travelling: what the word finder's /status would say, for the songs in this line, from what home reports. The
    player's own waiting rules (hold a song while its words are lined up or fixed) then work unchanged."""
    files, order, fix = {}, [], []
    if time.time() - TRAVEL["at"] < 20:
        with LOCK:
            es = ([STATE["now"]] if STATE["now"] else []) + list(STATE["queue"])
        for e in es:
            x, f = TRAVEL["songs"].get(e["yt"]) or {}, entry_file(e)
            if f and x.get("words") in ("queued", "working"):
                files[os.path.basename(f)] = x["words"]
                if x["words"] == "queued":
                    order.append(os.path.basename(f))
            if x.get("fixable"):
                fix.append(e["yt"])
    out = {"busy": "working" in files.values(), "files": files, "order": order, "fixable": fix, "travel": True, "home": TRAVEL["ok"]}
    out.update({k: v for k, v in (TRAVEL["wf"] or {}).items() if v is not None})
    return out


class TravelWords(BaseHTTPRequestHandler):
    """Travelling: answers on the word finder's port (the real one stays asleep on this PC)."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/words":
            body = travel_words((q.get("title") or [""])[0])
        elif u.path == "/status":
            body = travel_status()
        elif u.path == "/ok":
            body = travel_cached("okmap", "/api/remote/ok", 120) or {}
        elif u.path == "/redo":                                # "words were off": the report goes home
            body = travel_redo((q.get("file") or [""])[0])
        elif u.path == "/reports":                             # home's list / &mark=ok|off|drop&file=...
            body = travel_reports(u.query if q.get("mark") else "")
        else:
            body = {"travel": True}
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.send_header("access-control-allow-origin", "*")     # the TV screen asks from another port
        self.end_headers()
        self.wfile.write(data)


def travel_words_server():
    port = int(urllib.parse.urlparse(WF_URL).port or 5556)
    while True:
        try:
            srv = ThreadingHTTPServer(("0.0.0.0", port), TravelWords)
            log(f"travelling: words come from home ({HOME}); answering on port {port}")
            srv.serve_forever()
        except OSError as ex:                                  # the real word finder still has the port: it lets go when
            log("travelling: the words port is taken, trying again:", ex)   # it sees travel.json (at its next start)
            time.sleep(15)


# ---------------- this PC's own phone app ----------------
# The phone app and the guests' page are this PC's own program: app.py (karaoke-pc/app in this repository, port 8080),
# started from here. Until PC version 186 it was the ticker's program run in a "stand-in" mode (ticker.py --standin,
# fetched from the ticker's project); the names below (STANDIN, the folder "standin") are from then.
# - A travelling player ("Karaoke Go") starts it with the player and never looks for a ticker. (Until 186 it first
#   waited three missed checks, ~45 s, for a ticker that isn't there, and its front door pointed phones at the
#   ticker's address meanwhile: Andrew, Jan 1 2027, "Karaoke go should have nothing to do with bar night ticker".)
# - At home the ticker hosts the app while it is on (his choice, Dec 12), and this PC's own app runs while it is off.
#   One address always works: http://<this PC>/ (the app) and http://<this PC>/play (guests).
STANDIN = {"proc": None, "up": not HOME, "fails": 0, "oks": 0, "ticker": "", "since": 0.0, "note": "", "own_fails": 0, "own_off": False}
STANDIN_PORT = int(CFG.get("standin_port", 8080))
STANDIN_DIR = CFG.get("standin_dir") or r"C:\ProgramData\karaoke\standin"


def app_cmd(port):
    """How to start this PC's phone app on a port, or None if it isn't installed. app.py is ours; a PC that doesn't
    have it yet (an update that is half way), or on which it failed to start twice in a row, runs the ticker's
    program in its stand-in mode, as every PC did before version 186."""
    own, old = os.path.join(STANDIN_DIR, "app.py"), os.path.join(STANDIN_DIR, "ticker.py")
    if os.path.exists(own) and not STANDIN["own_off"]:
        place = ("travel:" + str(CFG.get("name") or "Karaoke Go")) if HOME else "home"
        return [sys.executable, own, "--port", str(port), "--place", place]
    if os.path.exists(old):
        return [sys.executable, old, "--standin", "--port", str(port)]
    return None


def ticker_hosts():
    seen = [STANDIN["ticker"]] if STANDIN["ticker"] else []
    return seen + [h for h in (CFG.get("ticker_hosts") or ["192.168.5.0", "ticker.local"]) if h not in seen]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):                       # the ticker never sends this page elsewhere: a redirect
        return None                                            # means it's some other device (it comes back as an error)


def is_ticker(ip):
    """Something answers on port 80 at the ticker's address: is it the ticker? Away from home (the PC taken to a
    friend's house) that address can belong to a printer or a TV, and guests were then sent to it. The ticker's own
    small fixed page says "Bar Ticker". False = clearly something else, None = can't tell (slow, cut off, busy)."""
    try:
        req = urllib.request.Request(f"http://{ip}/manifest.json", headers={"User-Agent": "barkaoke"})
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)   # straight to the device, never
        with direct.open(req, timeout=4) as r:                                                # through a proxy set in Windows
            return b"Bar Ticker" in r.read(4000)
    except urllib.error.HTTPError as e:
        return False if 300 <= e.code < 500 else None
    except Exception:
        return None


def ticker_answers():
    """True if the real ticker's page answers (any of its known addresses). Remembers the one that did."""
    if HOME:                                                  # a travelling player always serves its own phone pages: the
        return False                                          # ticker at home belongs to the PC at home, not to this one
    me = my_ips()
    for h in ticker_hosts():
        try:
            ip = socket.gethostbyname(h)
            if ip in me or ip.startswith("127."):             # never mistake this PC for the ticker
                continue
            with socket.create_connection((ip, 80), timeout=3):
                pass
            if is_ticker(ip) is False:                        # can't tell counts as the ticker, as before
                if STANDIN.get("other") != ip:
                    STANDIN["other"] = ip
                    log(f"{h} answers but it isn't the ticker (another device has that address here)")
                continue
            STANDIN["ticker"] = h
            return True
        except OSError:
            continue
    return False


def my_ips():
    out = set()
    try:
        out.update(i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    except OSError:
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:   # the address this PC uses on the home network
            sk.connect(("192.168.255.255", 9))
            out.add(sk.getsockname()[0])
    except OSError:
        pass
    return out


def travel_name():
    """A travelling player's name as people read it: "Karaoke Go" from "karaoke-go"."""
    return re.sub(r"[-_ ]+", " ", str(CFG.get("name") or "Karaoke Go")).strip().title() or "Karaoke Go"


def standin_running():
    p = STANDIN["proc"]
    return bool(p) and p.poll() is None


def standin_loop():
    while True:
        try:
            p = STANDIN["proc"]
            if p and p.poll() is not None and STANDIN.get("own"):      # our app stopped by itself
                if time.time() - STANDIN["since"] < 25 and not STANDIN["up"]:
                    STANDIN["own_fails"] += 1                          # ...right after starting: it can't run here
                    log(f"the phone app (app.py) stopped {int(time.time() - STANDIN['since'])} s after starting (see standin.log)")
                    if STANDIN["own_fails"] >= 2 and os.path.exists(os.path.join(STANDIN_DIR, "ticker.py")):
                        STANDIN["own_off"] = True
                        log("the phone app failed twice: running the older copy (ticker.py --standin) until the player restarts")
                STANDIN["proc"] = None
            if STANDIN["own_fails"] and STANDIN.get("own") and standin_running() and time.time() - STANDIN["since"] > 60:
                STANDIN["own_fails"] = 0                               # it runs: an early stop before this one was a one-off (an update swaps the app right after a restart)
            up = ticker_answers()
            STANDIN["fails"], STANDIN["oks"] = (0, STANDIN["oks"] + 1) if up else (STANDIN["fails"] + 1, 0)
            if STANDIN["fails"] >= 3 and STANDIN["up"]:        # ~45 s without an answer: it's off
                STANDIN["up"] = False
                log("the ticker isn't answering: this PC stands in for it")
            if STANDIN["oks"] >= 2 and not STANDIN["up"]:
                STANDIN["up"] = True
                log("the ticker is back")
                try:                                           # what the stand-in was set to (Jukebox on the PC / No music):
                    os.remove(os.path.join(STANDIN_DIR, "standin-mode.json"))   # the ticker decides again, next time starts fresh
                except OSError:
                    pass
            if not STANDIN["up"] and not standin_running() and CFG.get("standin", True) and not standin_listening():
                cmd = app_cmd(STANDIN_PORT)
                if cmd:
                    out = open(os.path.join(STANDIN_DIR, "standin.log"), "a")
                    STANDIN["proc"] = subprocess.Popen(cmd, cwd=STANDIN_DIR, stdout=out, stderr=out, **({"creationflags": HIDE} if HIDE else {}))
                    STANDIN["since"], STANDIN["note"], STANDIN["own"] = time.time(), "", cmd[1].endswith("app.py")
                    log("started the phone app:", os.path.basename(cmd[1]), " ".join(cmd[2:]))
                else:
                    STANDIN["note"] = "the phone app isn't installed on this PC yet"
            if STANDIN["up"] and standin_running():
                STANDIN["proc"].terminate()
                STANDIN["proc"] = None
        except Exception as e:
            log("stand-in:", e)
        time.sleep(15)


def standin_listening():
    try:
        with socket.create_connection(("127.0.0.1", STANDIN_PORT), timeout=1):
            return True
    except OSError:
        return False


def game_view():
    """The trivia game, for the TV screen (/api/game). The game lives in the phone pages' program (ticker.py), which
    this PC runs itself when there is no ticker: then this TV is where the questions and scores show. With a ticker
    on, the game is on the ticker and this says "off"."""
    if not standin_running():
        return {"state": "off"}
    try:
        with DIRECT.open(f"http://127.0.0.1:{STANDIN_PORT}/api/game", timeout=2) as r:
            return json.loads(r.read() or b"{}")
    except Exception:
        return {"state": "off"}


TRIV = {"on": False}


def trivia_watch():
    """Whether a trivia game shows on this TV (the stand-in runs it), every 2 s, so the open mic can play videos
    behind it (OM["trivia_video"]) without asking over the network while holding the lock."""
    while True:
        try:
            TRIV["on"] = game_view().get("state", "off") not in ("off", None)
        except Exception:
            TRIV["on"] = False
        time.sleep(2)


def trivia_bg():
    """Music videos behind trivia: on, and a game is showing on this TV."""
    return bool(OM.get("trivia_video") and TRIV["on"])


def updates_view():
    """What the last updates did on this PC, for someone who can't open a PowerShell window on it: /api/updates.
    Which place sync.ps1 checks (the move from bar-ticker to barkaoke, Dec 12, 2026), whether the old address is
    still watched as a safety net, the end of update.log and the firewall file."""
    k = os.path.dirname(HERE)                                  # C:\ProgramData\karaoke

    def text(name):
        try:
            with open(os.path.join(k, name), "rb") as f:
                b = f.read()
        except OSError:
            return None
        if b[:2] in (b"\xff\xfe", b"\xfe\xff"):               # PowerShell sometimes writes two bytes a letter
            return b.decode("utf-16", errors="replace")
        return b.decode("utf-8-sig", errors="replace")

    sync = text("sync.ps1") or ""
    m = re.search(r'^\$base\s*=\s*"https://raw\.githubusercontent\.com/([^"/]+/[^"/]+)/', sync, re.M)
    log = [x.rstrip()[:240] for x in (text("update.log") or "").splitlines() if x.strip()]
    return {"version": pc_version(), "installed": (text("version.txt") or "").strip()[:8],
            "checks": m.group(1) if m else ("" if sync else "sync.ps1 can't be read"),
            "keeps_what_updates_print": "*>&1" in sync,
            "old_sync_kept": text("sync-before-move.ps1") is not None,
            "old_address_number": (text("version-old-home.txt") or "").strip()[:8] or None,
            "log": log[-80:], "log_lines": len(log),
            "firewall": [x.strip() for x in (text("firewall.txt") or "").splitlines() if x.strip()][:20]}


STANDIN_TEST = threading.Lock()


def standin_test():
    """Can this PC run without the ticker? Starts the PC's own copy of the phone pages on a spare port for a few
    seconds, the same way standin_loop would, and reports whether they came up. Nothing guests use changes and the
    ticker doesn't have to be unplugged: /api/standin?test=1. (On Dec 11 these pages had crashed at start 174 times
    on Windows before anyone noticed; this is how to see it.)"""
    port = STANDIN_PORT + 1
    cmd = app_cmd(port)
    out = {"ok": False, "installed": bool(cmd), "program": os.path.basename(cmd[1]) if cmd else "", "front_door": FRONT["ok"], "ticker_up": STANDIN["up"],
           "ticker": STANDIN["ticker"], "addresses": sorted(my_ips()), "tv_code": guest_qr().get("url", "")}
    try:                                                       # what apply.ps1 found when it last set the firewall
        with open(os.path.join(os.path.dirname(STANDIN_DIR.rstrip("\\/")), "firewall.txt"), encoding="utf-8", errors="replace") as f:
            out["firewall"] = [x.strip() for x in f.read().splitlines() if x.strip()][:20]
    except OSError:
        out["firewall"] = []
    if not out["installed"]:
        out["why"] = "the pages aren't on this PC yet (C:\\ProgramData\\karaoke\\standin)"
        return out
    if not STANDIN_TEST.acquire(blocking=False):
        out["why"] = "a test is already running"
        return out
    logf = os.path.join(STANDIN_DIR, "standin-test.log")
    proc, t0 = None, time.time()
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with open(logf, "w") as f:
            proc = subprocess.Popen(cmd, cwd=STANDIN_DIR, stdout=f, stderr=f, **({"creationflags": HIDE} if HIDE else {}))
        got = {}
        while time.time() - t0 < 25 and proc.poll() is None and len(got) < 2:
            for name, path in (("guest_page", "/play"), ("app", "/")):
                if name not in got:
                    try:
                        with direct.open(f"http://127.0.0.1:{port}{path}", timeout=3) as r:
                            body = r.read()
                        got[name] = {"bytes": len(body), "music_only": b"data-place=" in body}      # (the PC's pages say where they are; the ticker's own never do)
                    except Exception:
                        pass
            if len(got) < 2:
                time.sleep(1)
        out.update(got)
        out["secs"] = round(time.time() - t0, 1)
        if proc.poll() is not None:
            out["why"] = f"the pages stopped by themselves (exit {proc.poll()})"
        out["ok"] = all(got.get(k, {}).get("bytes", 0) > 1000 and got[k]["music_only"] for k in ("guest_page", "app"))
        if not out["ok"] and "why" not in out:
            out["why"] = "the pages didn't answer in 25 s"
    except Exception as e:
        out["why"] = f"{type(e).__name__}: {e}"[:200]
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
        try:
            with open(logf, encoding="utf-8", errors="replace") as f:
                out["log"] = [x.rstrip()[:200] for x in f.read().splitlines() if x.strip()][-12:]
        except OSError:
            out["log"] = []
        STANDIN_TEST.release()
    return out


def front_door(handler, path):
    """/ or /app -> the phone app, /play -> the guest page: on the ticker when it's on, else on this PC."""
    page = path if path in ("/ipad", "/ipad-play") else "/play" if path.startswith("/play") else "/"
    q = urllib.parse.urlparse(handler.path).query
    if q and re.fullmatch(r"[\w=&.%-]{1,80}", q):             # (/play?admin=1 keeps its question mark part)
        page += "?" + q
    host = (handler.headers.get("host") or "").rsplit(":", 1)[0] or "localhost"
    if STANDIN["up"]:
        return handler.reply(302, b"", "text/plain", {"location": f"http://{STANDIN['ticker'] or ticker_hosts()[0]}{page}"})
    if standin_listening():
        return handler.reply(302, b"", "text/plain", {"location": f"http://{host}:{STANDIN_PORT}{page}"})
    msg = STANDIN["note"] or (f"{travel_name()} is starting. One moment…" if HOME else "The ticker is off, so the karaoke PC is taking over. One moment…")
    body = (f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<meta http-equiv=refresh content=4><body style='font:20px system-ui;background:#0b0e14;color:#fff;text-align:center;padding:25vh 6vw'>"
            f"🎤<p>{msg}</p></body>").encode()
    return handler.reply(200, body, "text/html; charset=utf-8")


# ---- the front door carries the app itself (Andrew, Dec 29: "Bar ticker is down or off but want to use the same app
# ... cant we have it wait for 60 then switch to Karaoke PC version") ----
# The app on his phone was saved from the ticker's own address: with the ticker off nothing answers there, so no page
# of ours can load, let alone switch. The front door used to answer "/" with a redirect (to the ticker, or to this PC's
# copy of the app on :8080), so an icon saved from it was again an icon for one of the two. Now "/" and everything
# under it except the guests' /play page is PASSED THROUGH: http://<this PC>/ IS the app, on the ticker when it
# answers and on this PC's copy when it doesn't. One address, one icon. Pages get a few lines added that ask
# /front/where every 5 s and reload when the answer changes sides, with a line on screen while neither answers
# (the ~45 s it takes to call the ticker off, plus this PC's copy starting = his "wait for 60").
# Guests' /play keeps the redirect it always had (the TV's code): nothing changes for them.
FRONT_HOP = ("connection", "keep-alive", "proxy-connection", "transfer-encoding", "te", "trailer", "upgrade", "host",
             "content-length", "accept-encoding", "expect")
FRONT_WATCH = (
    '<script>(function(){var side="%s",bar=null;'
    'function say(t){if(!bar){bar=document.createElement("div");bar.style.cssText="position:fixed;left:0;right:0;top:0;z-index:99999;'
    'background:#1b6cf2;color:#fff;font:600 15px system-ui,-apple-system,sans-serif;text-align:center;padding:12px 10px;'
    'padding-top:calc(12px + env(safe-area-inset-top))";(document.body||document.documentElement).appendChild(bar);}bar.textContent=t;}'
    'function check(){var x=new XMLHttpRequest();x.open("GET","/front/where?t="+Date.now());x.timeout=4000;'
    'x.onload=function(){var j;try{j=JSON.parse(x.responseText);}catch(e){return;}'
    'if(j.side===side){if(bar){bar.parentNode.removeChild(bar);bar=null;}return;}'
    'if(j.side==="wait"){say(side==="ticker"?"The ticker isn\'t answering. The karaoke PC takes over in about a minute\u2026":'
    '"One moment: switching\u2026");return;}'
    'say(j.side==="pc"?"The ticker is off: switching to the karaoke PC\'s version\u2026":"The ticker is back: switching to it\u2026");'
    'setTimeout(function(){location.reload();},1500);};x.send();}'
    'setInterval(check,5000);})();</script>')


def front_side():
    """Which one the front door's pages are on right now: "ticker", "pc" (this PC's copy of the app), or "wait"
    (the ticker has stopped answering and this PC's copy isn't up yet, or the other way round)."""
    if STANDIN["up"]:                                          # (one missed check is nothing: the Pi is slow sometimes)
        return "wait" if STANDIN["fails"] >= 2 or time.time() - FRONT.get("miss", 0) < 20 else "ticker"
    return "pc" if standin_listening() else "wait"


def front_target():
    """(side, host, port) the front door passes things to, or None while neither is there."""
    if STANDIN["up"]:
        return "ticker", (STANDIN["ticker"] or ticker_hosts()[0]), int(CFG.get("ticker_port", 80))
    if standin_listening():
        return "pc", "127.0.0.1", STANDIN_PORT
    return None


def front_wait(handler, wants_page):
    if not wants_page:                                         # a button or a refresh from the app while neither answers
        return handler.reply(503, {"error": f"{travel_name()} is starting. Try again in a moment." if HOME else
                                   "The ticker isn't answering. The karaoke PC takes over in about a minute.", "wait": True})
    msg = STANDIN["note"] or (f"{travel_name()} is starting. One moment…" if HOME else "The ticker is off, so the karaoke PC is taking over. About a minute…")
    body = (f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<meta name=apple-mobile-web-app-capable content=yes><meta http-equiv=refresh content=4>"
            f"<body style='font:20px system-ui;background:#0b0e14;color:#fff;text-align:center;padding:25vh 6vw'>"
            f"🎤<p>{msg}</p></body>").encode()
    return handler.reply(200, body, "text/html; charset=utf-8")


def front_pass(handler):
    """Pass one request through to the ticker or to this PC's copy of the app, and its answer back."""
    u = urllib.parse.urlparse(handler.path)
    if not handler.path.startswith("/"):
        return handler.reply(400, {"error": "not here"})
    path = handler.path if u.path != "/app" else "/" + ("?" + u.query if u.query else "")
    wants_page = handler.command == "GET" and "text/html" in (handler.headers.get("accept") or "")
    n = int(handler.headers.get("content-length") or 0)
    tgt = front_target()
    if not tgt:
        if n:
            handler.rfile.read(min(n, 4_000_000))
        return front_wait(handler, wants_page)
    side, host, port = tgt
    conn = None
    try:
        conn = http.client.HTTPConnection(host, port, timeout=4)   # there or not, quickly...
        conn.connect()
        conn.sock.settimeout(120)                                  # ...then as long as the slowest thing the app asks for
        conn.putrequest(handler.command, path, skip_host=True, skip_accept_encoding=True)
        conn.putheader("Host", handler.headers.get("host") or host)
        for k, v in handler.headers.items():
            if k.lower() not in FRONT_HOP:
                conn.putheader(k, v)
        conn.putheader("X-Forwarded-For", handler.client_address[0])
        if n or handler.command in ("POST", "PUT"):
            conn.putheader("Content-Length", str(n))
        conn.putheader("Connection", "close")
        conn.endheaders()
        left = n
        while left > 0:                                        # (pictures and videos for the ticker go through in pieces)
            chunk = handler.rfile.read(min(65536, left))
            if not chunk:
                break
            conn.send(chunk)
            left -= len(chunk)
        r = conn.getresponse()
    except Exception as e:
        if conn:
            conn.close()
        if side == "ticker":                                   # the ticker didn't take it: the pages say so at once
            FRONT["miss"] = time.time()                        # (whether it is really off is still standin_loop's call)
        return front_wait(handler, wants_page)
    try:
        ctype = r.getheader("content-type") or ""
        heads = [(k, v) for k, v in r.getheaders() if k.lower() not in FRONT_HOP and k.lower() != "location"]
        loc = r.getheader("location")
        if loc:                                                # stay at the front door's address
            for pre in (f"http://{host}:{port}", f"http://{host}"):
                if loc.startswith(pre + "/") or loc == pre:
                    loc = loc[len(pre):] or "/"
                    break
            heads.append(("Location", loc))
        length = r.getheader("content-length")
        page = handler.command == "GET" and r.status == 200 and ctype.startswith("text/html")
        if page or length is None:
            body = r.read() if handler.command != "HEAD" else b""
            if page:
                watch = (FRONT_WATCH % side).encode()
                i = body.rfind(b"</body>")
                body = body[:i] + watch + body[i:] if i >= 0 else body + watch
            handler.send_response(r.status)
            for k, v in heads:
                handler.send_header(k, v)
            handler.send_header("Content-Length", str(len(body)))
            handler.end_headers()
            handler.wfile.write(body)
        else:
            handler.send_response(r.status)
            for k, v in heads:
                handler.send_header(k, v)
            handler.send_header("Content-Length", length)
            handler.end_headers()
            while handler.command != "HEAD":
                chunk = r.read(65536)
                if not chunk:
                    break
                handler.wfile.write(chunk)
    except Exception:
        pass                                                   # the phone went away mid-answer
    finally:
        conn.close()


class Front(BaseHTTPRequestHandler):
    """Port 80 on this PC: the front door. http://<this PC>/ is the app (passed through to the ticker, or to this
    PC's copy when the ticker is off); /play sends guests to the guest page on whichever is there."""
    def log_message(self, *a):
        pass

    def reply(self, code, obj, ctype="application/json", extra=None):
        data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("content-length", str(len(data)))
        self.send_header("cache-control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/front/where":                             # the pages ask which side answers now
            return self.reply(200, {"side": front_side(), "ticker_up": bool(STANDIN["up"])})
        if path.startswith("/play") or HOME or not CFG.get("front_pass", True):
            return front_door(self, path)                      # guests, and a travelling player: the redirect, as always
        if not lan_caller(self):
            return self.reply(403, {"error": "only from the home network"})
        front_pass(self)

    def do_POST(self):
        if HOME or not CFG.get("front_pass", True) or not lan_caller(self):
            return self.reply(404, {"error": "not here"})
        front_pass(self)

    do_PUT = do_DELETE = do_HEAD = do_POST


FRONT = {"ok": False}


def admin_only(h):
    """On a travelling player (Karaoke Go), the controls that move the PC's mouse, type on it, open / close windows or
    change its sound answer only to the PC itself: its phone app (the stand-in on :8080) passes them on after the admin
    PIN. Anyone else on a friend's Wi-Fi gets a refusal. The bar PC (no "home") is unchanged. (Andrew, Dec 16: yes to
    a PIN on these before Karaoke Go travels.)"""
    if not HOME:
        return False
    ip = h.client_address[0]
    if ip.startswith("::ffff:"):
        ip = ip[7:]
    return ip not in ("127.0.0.1", "::1")


def lan_caller(h):
    """Is this request from the home network (or this PC, or Tailscale), and not from somewhere out on the internet?"""
    ip = h.client_address[0]
    if ip.startswith("::ffff:"):
        ip = ip[7:]
    return (ip in ("127.0.0.1", "::1") or ip.startswith(("192.168.", "10.", "100.")) or
            any(ip.startswith("172.%d." % n) for n in range(16, 32)))


def lan_ip():
    """This PC's address on the home network (what a phone would type)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("192.168.255.255", 9))
            return sk.getsockname()[0]
    except OSError:
        return ""


def guest_qr():
    """The TV's "scan to pick your song" code, pointing at this PC's front door (so it works with the ticker on or
    off). {"n": squares per side, "q": "0101...", "url": ...}, or {} when it can't be made (the TV keeps its old code)."""
    ip = lan_ip()
    if not ip or ip.startswith("127."):
        return {}
    port = int(CFG.get("front_port", 80))
    url = f"http://{ip}/play" if FRONT["ok"] and port == 80 else f"http://{ip}:{port}/play" if FRONT["ok"] else f"http://{ip}:{CFG['port']}/play"
    try:
        import segno
        m = segno.make(url, error="m", micro=False).matrix
        return {"n": len(m), "q": "".join("1" if v else "0" for row in m for v in row), "url": url}
    except Exception:
        return {}


def front_loop():
    port = int(CFG.get("front_port", 80))
    while port:
        try:
            srv = ThreadingHTTPServer(("0.0.0.0", port), Front)
            FRONT["ok"] = True
            srv.serve_forever()
        except Exception as e:
            FRONT["ok"] = False
            log(f"front door on port {port}: {e} (http://<this PC>:{CFG['port']}/app still works)")
            time.sleep(300)


# ---------------- web ----------------
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def reply(self, code, obj, ctype="application/json", extra=None):
        data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("content-length", str(len(data)))
        self.send_header("cache-control", "no-store")
        self.send_header("access-control-allow-origin", "*")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def media(self, rel):
        path = os.path.realpath(os.path.join(CFG["songs"], urllib.parse.unquote(rel)))
        if not path.startswith(os.path.realpath(CFG["songs"])) or not os.path.isfile(path):
            return self.reply(404, {"error": "no such song"})
        size = os.path.getsize(path)
        rng = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("range") or "")
        start, end = 0, size - 1
        if rng:
            if rng.group(1):
                start = int(rng.group(1))
                end = int(rng.group(2)) if rng.group(2) else size - 1
            elif rng.group(2):
                start = max(0, size - int(rng.group(2)))
        end = min(end, size - 1)
        self.send_response(206 if rng else 200)
        self.send_header("content-type", "video/mp4")
        self.send_header("accept-ranges", "bytes")
        self.send_header("content-length", str(end - start + 1))
        if rng:
            self.send_header("content-range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = f.read(min(256 * 1024, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path in ("/remote", "/remote.html"):                # this PC's mouse and keyboard, from a phone or an old iPad
            if admin_only(self):
                return self.reply(403, {"error": "Open the remote from Karaoke Go's admin app (PIN)"})
            with open(os.path.join(HERE, "remote.html"), "rb") as f:
                return self.reply(200, f.read().replace(b"{{VER}}", pc_version().encode()), "text/html; charset=utf-8")
        if u.path in ("/", "/tv"):
            with open(os.path.join(HERE, "tv.html"), "rb") as f:
                return self.reply(200, f.read().replace(b"{{VER}}", pc_version().encode()), "text/html; charset=utf-8")
        if u.path.startswith("/media/"):
            return self.media(u.path[len("/media/"):])
        if u.path in ("/app", "/play"):                        # the front door, also on this port
            return front_door(self, "/" if u.path == "/app" else "/play")
        if u.path == "/api/qr":
            return self.reply(200, guest_qr())
        if u.path == "/api/wifi":                              # this PC's Wi-Fi: where it is, what's nearby (wifi_view)
            if not lan_caller(self):
                return self.reply(403, {"ok": False, "error": "Only from the home network"})
            return self.reply(200, wifi_view(scan="scan=1" in (u.query or "")))
        if u.path == "/api/game":                              # the trivia game this PC's own phone pages are running
            return self.reply(200, game_view())
        if u.path == "/api/updates":                           # what the last updates did (see updates_view)
            return self.reply(200, updates_view())
        if u.path == "/api/standin" and q.get("test"):         # can this PC run without the ticker? (takes up to 25 s)
            return self.reply(200, standin_test())
        if u.path == "/api/standin":
            return self.reply(200, {"ticker_up": STANDIN["up"], "ticker": STANDIN["ticker"], "running": standin_running(),
                                    "listening": standin_listening(), "front": FRONT["ok"], "note": STANDIN["note"], "ips": sorted(my_ips())})
        if u.path == "/api/remote/files":                      # word finder: files a travelling player has in its line
            return self.reply(200, remote_files())
        if u.path == "/api/remote/openmic":                    # a travelling player stocks its open mic from these
            return self.reply(200, open_mic_list())
        if u.path == "/api/remote/ok":                         # a travelling player: {youtube id: 1 words good / 0 not yet}
            return self.reply(200, WORDS_OK["ok"])
        if u.path in ("/api/remote/redo", "/api/remote/reports"):   # a travelling player: "words were off" on a song / the list (this PC's word finder keeps it)
            try:
                with urllib.request.urlopen(WF_URL + u.path[len("/api/remote"):] + (("?" + u.query) if u.query else ""), timeout=8) as r:
                    return self.reply(200, r.read())
            except Exception:
                return self.reply(200, {"ok": False, "rows": [], "why": "the word finder isn't answering"})
        if u.path == "/api/remote/words":                      # a travelling player: a song's words, from this PC's word finder
            try:
                with urllib.request.urlopen(WF_URL + "/words?title=" + urllib.parse.quote((q.get("title") or [""])[0]), timeout=8) as r:
                    return self.reply(200, r.read())
            except Exception:
                return self.reply(200, {"status": "none", "why": "the word finder isn't answering"})
        if u.path == "/api/ready" and HOME:                    # travelling: home's whole library is what guests can pick from
            got = travel_cached("ready", "/api/ready", 60)
            if got:
                return self.reply(200, got)
        if u.path == "/api/ready":                             # every song on the PC, for the guest page's "ready now" marks:
            # {kind: {song name squeezed: [1 words checked / 0 not yet, youtube id, title, seconds, channel]}}: with the
            # id in hand the guest page can put a ready song in line at once, without searching first
            out = {"karaoke": {}, "video": {}}
            for y, v in list(LIB.items()):
                k = norm(song_name(v.get("title"))).replace(" ", "").replace("'", "")
                if v.get("kind") == "video" and (someone_else(v.get("title"), v.get("channel")) or not_the_record(v.get("title"))):
                    continue                                   # somebody else singing it, a concert, a cover: never the one-tap pick
                if k and v.get("kind") in out and have(y) and y not in TRIES.get("_wrong", []):
                    ok = 1 if WORDS_OK["ok"].get(y) else 0
                    mine = y in TRIES.get("_chosen", [])       # the owner's pick is the one-tap pick
                    if k not in out[v["kind"]] or mine or (ok > out[v["kind"]][k][0] and out[v["kind"]][k][1] not in TRIES.get("_chosen", [])):
                        out[v["kind"]][k] = [ok, y, str(v.get("title") or "")[:160], int(v.get("dur") or 0), str(v.get("channel") or "")[:60]]
            return self.reply(200, out)
        if u.path == "/api/info":
            kinds = {k: sum(1 for y, v in lib_items() if v.get("kind") == k and have(y)) for k in ("karaoke", "video")}
            return self.reply(200, {"app": "barkaoke", "ver": 1, "version": pc_version(), "code": CODE_ID, "songs_move": SONGS_MOVE, "mem": mem_info(), "gfx": GFX, "tv_fixes": TV_FIX, "prep": PREP, "songs": len(LIB), "kinds": kinds, "songs_dir": CFG["songs"],
                                    "free_gb": round(free_gb(), 1), "c_free_gb": round(shutil.disk_usage(os.path.abspath(os.sep)).free / 1e9, 1), "downloads_waiting": sum(1 for x in DL.jobs if x["status"] == "waiting"),
                                    "mend_left": sum(1 for y, v in lib_items() if not v.get("channel") and not v.get("mend")),   # rebuilt songs still waiting for their details
                                    "spare_min": round((time.time() - os.path.getmtime(LIB_BAK)) / 60) if os.path.exists(LIB_BAK) else None,   # how old the spare copy of the list is
                                    "travel": {"home": HOME, "ok": TRAVEL["ok"], "err": TRAVEL["err"], "home_version": TRAVEL["home_version"],
                                               "name": str(CFG.get("name") or socket.gethostname())} if HOME else None,
                                    "traveller": REMOTE["who"] if time.time() - REMOTE["seen"] < 30 else "",
                                    "traveller_diag": REMOTE.get("diag") if time.time() - REMOTE["seen"] < 30 else None,
                                    "traveller_last": {k: v for k, v in TRAVELLER_LAST.items() if not k.startswith("_")} or None})
        if u.path == "/api/tv":
            return self.reply(200, tv_state())
        if u.path == "/api/better":                           # word finder: this one grades poorly, try another upload
            kind = q.get("kind", ["karaoke"])[0]
            return self.reply(200, {"yt": better_version(q.get("file", [""])[0], "video" if kind == "video" else "karaoke")})
        if u.path == "/api/retire":                           # word finder: we have a better version of this song
            return self.reply(200, {"ok": retire(q.get("file", [""])[0])})
        if u.path == "/now_playing":
            if (q.get("from") or [""])[0] == "ticker":
                STATE["ticker_asked"] = time.time()            # the ticker (or its stand-in) is on karaoke: the open mic may play
            return self.reply(200, now_playing())
        if u.path == "/get_queue":
            return self.reply(200, get_queue())
        if u.path == "/queue/downloads":
            return self.reply(200, DL.status())
        if u.path == "/api/open_mic":                           # the open mic: on/off, which genre, songs a genre
            return self.reply(200, om_view())
        if u.path == "/api/audio":                              # this PC's sound: outputs plugged in, which one, how loud,
            out = audio_view()                                  # and the sound tune ("eq")
            out["eq"] = tune_view()
            return self.reply(200, out)
        if u.path == "/api/corner/shot":                        # a look at this PC's screen, for a browser on this PC only
            if self.client_address[0] not in ("127.0.0.1", "::1"):
                return self.reply(403, {"error": "only from the PC itself"})
            try:
                return self.reply(200, corner_shot(bool(q.get("zoom"))), "image/png")
            except Exception as e:
                return self.reply(500, {"error": str(e)[:200]})
        if u.path == "/api/corner":                             # the game in the corner (corner_view)
            return self.reply(200, corner_view())
        if u.path == "/api/alts":
            try:
                return self.reply(200, alts((q.get("id") or [""])[0]))
            except ValueError as e:
                return self.reply(400, {"error": str(e)})
        if u.path == "/api/search":
            qq = (q.get("q") or [""])[0].strip()
            if not qq:
                return self.reply(400, {"error": "Type a song"})
            return self.reply(200, {"results": search(qq, (q.get("kind") or ["video"])[0])})
        if u.path == "/api/state":
            with LOCK:
                tl = timeline()
                return self.reply(200, {"now": public(STATE["now"]), "queue": [public(e, tl) for e in STATE["queue"]],
                                        "volume": STATE["volume"], "pos": round(player_pos(), 1), "version": pc_version()})
        self.reply(404, {"error": "not here"})

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        raw = self.rfile.read(n) if n else b""
        try:
            j = json.loads(raw or b"{}") if raw[:1] in (b"{", b"[") or not raw else {}
        except ValueError:
            j = {}
        u = urllib.parse.urlparse(self.path)
        try:
            if u.path == "/api/player":                         # the TV screen reports where it is
                with LOCK:
                    p = STATE["player"]
                    p.update(pos=float(j.get("pos") or 0), paused=bool(j.get("paused")), at=time.time(),
                             id=j.get("id"), dur=float(j.get("dur") or 0))
                    p["tune"] = str(j.get("tune") or "")[:80]    # the sound tune on the TV page: on / flat / off / wait / ...
                    now = STATE["now"]
                    mine = bool(now and j.get("id") == now["id"])
                    again = False
                    if mine:
                        # A safety net for the TV page starting a song over at its end (its "ended" never arrived:
                        # Karaoke Go, Dec 25, "it just repeats"): the page had reported the last 2 seconds of this
                        # song and is now back in its first 5 with nobody having asked for that = the song is over.
                        if p.get("top_id") != now["id"]:
                            p["top_id"], p["top"] = now["id"], 0.0
                        again = bool(p["dur"] > 30 and p["top"] >= p["dur"] - 2.0 and p["pos"] < 5.0 and now.get("seek") is None
                                     and time.time() - now.get("restart_at", 0) > 15 and not j.get("ended"))
                        p["top"] = 0.0 if again else max(p["top"], p["pos"])
                        if again:
                            log("the TV started", now["title"], "over at its end: that was the end of it, next")
                    if (j.get("ended") or again) and mine:
                        advance()
                    elif j.get("error") and now and j.get("id") == now["id"]:
                        log("TV couldn't play", now["title"], j.get("error"))
                        advance()
                    if j.get("seeked") and now and j.get("id") == now["id"]:
                        now["seek"] = None                     # done
                    if j.get("cmd_done") and STATE.get("cmd") and STATE["cmd"]["n"] == j["cmd_done"]:
                        STATE["cmd"] = None
                return self.reply(200, tv_state())
            if u.path == "/api/remote/line":                    # a travelling player's line (see remote_line)
                return self.reply(200, remote_line(j, self.client_address[0]))
            if u.path == "/api/add":
                e = add(j.get("who"), j.get("yt"), j.get("title") or "", j.get("kind"), j.get("channel", ""), int(j.get("dur") or 0))
                return self.reply(200, {"ok": True, "entry": public(e)})
            if u.path == "/api/prep":
                songs = [x for x in (j.get("songs") or []) if isinstance(x, dict)]
                threading.Thread(target=prep, args=(songs,), daemon=True).start()
                return self.reply(200, {"ok": True, "songs": len(songs)})
            if u.path == "/api/control" and j.get("do") == "swap":
                e = swap(j.get("id"), j.get("yt"), j.get("title") or "", j.get("channel", ""), int(j.get("dur") or 0))
                return self.reply(200, {"ok": True, "entry": public(e)})
            if u.path == "/api/audio":                          # {"device": id} / {"volume": 0-100} / {"step": +1/-1} / {"mute": bool}
                if admin_only(self):
                    return self.reply(403, {"ok": False, "error": "Only through Karaoke Go's admin app (PIN)"})
                if "eq" in j:                                   # / {"eq": {"on", "cut", "bass", "voice", "treble", "reset"}}
                    tune_set(j["eq"])
                out = audio_set(j) if any(k in j for k in ("device", "volume", "step", "mute")) else audio_view()
                out["eq"] = tune_view()
                return self.reply(200, out)
            if u.path == "/api/corner/recipe":                  # how the game window is dressed (see CORNER_RECIPE): this PC only
                if self.client_address[0] not in ("127.0.0.1", "::1"):
                    return self.reply(403, {"error": "only from the PC itself"})
                with CORNER_LOCK:
                    if j.get("reset"):
                        CORNER["recipe"] = None
                    else:
                        cur = CORNER["recipe"] if isinstance(CORNER.get("recipe"), dict) else {}
                        CORNER["recipe"] = dict(cur, **{k: v for k, v in j.items() if k in CORNER_RECIPE})
                    corner_save()
                    if os.name == "nt" and CORNER["on"]:
                        if j.get("reopen"):
                            corner_open()
                        else:
                            corner_place()
                return self.reply(200, corner_view())
            if u.path == "/api/input":
                if admin_only(self):
                    return self.reply(403, {"ok": False, "error": "Only through Karaoke Go's admin app (PIN)"})                          # the /remote page: this PC's mouse and keyboard from a phone
                if not lan_caller(self):
                    return self.reply(403, {"ok": False, "error": "Only from the home network"})
                return self.reply(200, remote_input(j))
            if u.path == "/api/corner/input":
                if admin_only(self):
                    return self.reply(403, {"ok": False, "error": "Only through Karaoke Go's admin app (PIN)"})                   # the phone as the mouse, while the game window is big
                return self.reply(200, corner_input(j))
            if u.path == "/api/corner":
                if admin_only(self):
                    return self.reply(403, {"ok": False, "error": "Only through Karaoke Go's admin app (PIN)"})                         # the game in the corner: see corner_set
                return self.reply(200, corner_set(j))
            if u.path == "/api/wifi":                           # join a network: only through the phone pages on this PC (admin PIN)
                if self.client_address[0] not in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
                    return self.reply(403, {"ok": False, "error": "Use the admin page"})
                if j.get("join"):
                    return self.reply(200, wifi_join(j))
                return self.reply(200, wifi_view(scan=bool(j.get("scan"))))
            if u.path == "/api/quiet":
                if admin_only(self):
                    return self.reply(403, {"ok": False, "error": "Only through Karaoke Go's admin app (PIN)"})                          # music off now: the open mic's song ends (quiet_now)
                return self.reply(200, quiet_now())
            if u.path == "/api/jukebox":
                if admin_only(self):
                    return self.reply(403, {"ok": False, "error": "Only through Karaoke Go's admin app (PIN)"})                        # jukebox on this PC: open mic off, Spotify in front (jukebox_pc)
                return self.reply(200, jukebox_pc(bool(j.get("on"))))
            if u.path == "/api/update_now":
                if admin_only(self):
                    return self.reply(403, {"ok": False, "error": "Only through Karaoke Go's admin app (PIN)"})                     # install the newest version without waiting (update_now)
                return self.reply(200, update_now())
            if u.path == "/api/open_mic":                       # {"on": true/false, "genres": [] (any) / ["newcountry", "rock"...]}
                with LOCK:
                    if "on" in j:
                        OM["on"] = bool(j["on"])
                        if not OM["on"] and (STATE.get("now") or {}).get("open_mic"):
                            advance()                            # off: stop the song it's playing now
                    if "genres" in j:
                        OM["genres"] = [g for g in (j["genres"] or []) if g in GENRES]
                    if "trivia_video" in j:                     # music videos behind trivia on this TV (Andrew, Dec 24)
                        OM["trivia_video"] = bool(j["trivia_video"])
                    if isinstance(j.get("hits"), list):          # the ticker: the songs played most in the basement
                        hits = [{"track": str(h.get("track") or "")[:120], "artist": str(h.get("artist") or "")[:120]}
                                for h in j["hits"][:200] if isinstance(h, dict) and h.get("track")]
                        if hits != OM.get("hits"):
                            OM["hits"] = hits
                            _HITS["ver"] += 1
                    om_save()
                return self.reply(200, om_view())
            if u.path == "/api/control":
                control(j.get("do"), j.get("value", j.get("id")))
                return self.reply(200, {"ok": True})
            if u.path == "/skip":
                control("skip")
            elif u.path == "/pause":
                control("pause")
            elif u.path == "/vol_up":
                control("volume", STATE["volume"] + 0.1)
            elif u.path == "/vol_down":
                control("volume", STATE["volume"] - 0.1)
            elif u.path.startswith("/volume/"):
                control("volume", u.path.rsplit("/", 1)[1])
            else:
                return self.reply(404, {"error": "not here"})
            return self.reply(200, {"ok": True})
        except ValueError as e:
            return self.reply(400, {"error": str(e)})


def open_tv():
    """The TV screen: full screen in Edge (or Chrome), sound allowed to start by itself."""
    if not CFG.get("open_tv") or os.name != "nt":
        return
    cands = [CFG.get("browser"), r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    exe = next((c for c in cands if c and os.path.exists(c)), None)
    if not exe:
        log("no browser found for the TV screen")
        return
    prof = os.path.join(HERE, "tv-browser")
    url = "http://localhost:%d/tv" % int(CFG["port"])
    args = [exe, "--kiosk", url, "--no-first-run", "--autoplay-policy=no-user-gesture-required",
            "--user-data-dir=" + prof, "--disable-features=Translate", "--noerrdialogs", "--disable-session-crashed-bubble",
            # (the page keeps reporting every half second even with Spotify or another window over it: keep_tv takes
            #  a page that stops reporting for a crashed one)
            "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows"]
    if "msedge" in exe.lower():
        args.insert(2, "--edge-kiosk-type=fullscreen")
    global TVP
    if HOME:
        args += LIGHT_EDGE                               # (Karaoke Go: see LIGHT_EDGE)
    TVP = subprocess.Popen(args)


# A travelling player (Karaoke Go's Atom, 4 GB) runs its two Edge windows (the TV page and the game in the corner)
# without the extras that work in the background: extensions, sync, Edge's own update and background downloads.
# The bar PC is left as it is (Andrew, Dec 16: "anything we can do to help this smaller computer ... don't change any
# other app").
LIGHT_EDGE = ["--disable-extensions", "--disable-sync", "--disable-background-networking", "--disable-component-update",
              "--disable-default-apps", "--no-pings", "--disable-breakpad",
              # the QR code (a canvas) showed as a blank white box on Karaoke Go's TV (Dec 16 photo) while the pages
              # also crashed with STATUS_ACCESS_VIOLATION: the old Atom graphics driver. Canvases are drawn without it.
              "--disable-accelerated-2d-canvas"]


# ---------------- the game in the corner ----------------
# Andrew, Dec 15 2026: "could you do Picture in Picture of YouTube tv or prime video or Netflix any music video going
# so I like a small picture of the game in the corner". The TV can only show one input, so the game comes in on this
# PC instead: a second Edge window, kept on top of the TV screen in a corner. It has its own browser profile
# (corner-browser) so a sign-in to YouTube TV / Netflix / Prime stays put. Andrew signs in himself at the PC.
# It can't be put INSIDE the TV page: YouTube TV, Netflix and Prime refuse to load inside another site's page.
# (No remote-debugging port on purpose: Google refuses sign-ins in a browser that has one.)
#   no frame    Edge draws its own title bar on such a window and nothing switches it off (and a full-screen Edge
#               window can't be shrunk: v127 tried, Edge snaps it straight back to the whole screen. Andrew: "It's
#               just full screen over karaoke"). So the window is CUT to the web page inside it: Edge keeps a child
#               window exactly over the page (content_rect), the window is placed so that part lands on the corner,
#               and everything around it (title bar, borders) is cut away with a window region.
#   on top      made "always on top", checked every 2 seconds; if the TV page still sits above it (v126: Andrew,
#               "doesn't go in front of karaoke site"), it is tied to the TV page's window so it has to be above it.
#   channels    a link opens it at a game (paste one from the YouTube TV app's Share button); links can be saved
#               as named buttons ("favs"). "big" puts it in the middle and lets the phone work the PC's mouse
#               (corner_input): that is how a game is picked from the phone.
# What the placing found is in /api/corner under "win" (so it can be checked from afar).
CORNER_FILE = os.path.join(HERE, "corner.json")
CORNER_SITES = {
    "yttv": ("YouTube TV", "https://tv.youtube.com/live"),
    "espn": ("ESPN", "https://www.espn.com/watch/"),
    "prime": ("Prime Video", "https://www.primevideo.com/"),       # (the amazon.com address shows the shop; Andrew, Dec 15)
    "netflix": ("Netflix", "https://www.netflix.com/browse"),
    "peacock": ("Peacock", "https://www.peacocktv.com/watch/sports"),
    "youtube": ("YouTube", "https://www.youtube.com/"),
}
CORNER_SIZES = {"s": 0.25, "m": 0.33, "l": 0.42}         # width, as a share of the screen (16:9 picture)
CORNER = {"on": False, "site": "yttv", "url": "", "spot": "br", "size": "m", "sound": False, "big": False, "favs": [],
          "recipe": None}
if HOME:                                                 # Karaoke Go (Atom, 4 GB): start small, top left (Andrew's spot).
    CORNER.update(spot="tl", size="s")                   # A small picture also makes the service pick a lighter stream.
CORNER_P = None
CORNER_LOCK = threading.RLock()
CORNER_MSG = [""]
CORNER_OPENED = [0.0]                                    # when the window was last opened
CORNER_WIN = {}                                          # what the last placing found (shown as "win")
CORNER_PIDS = {"at": 0.0, "pids": set()}
CORNER_FIT = {}                                          # (asked w, h) -> the picture size the browser really gives
# What happened to the game window lately, newest last, one plain line each with its day and time: what was asked
# from the app, the window opening, what it showed, it going behind the karaoke page or closing by itself. Kept in a
# small file so it outlives a restart, shown in /api/corner ("history") and sent home in a traveller's report.
# Why: Andrew, Dec 31 12:07 am, "Karaoke go game on screen not working". By the time it could be looked at the game
# was off again and the PC said nothing about the try: no message, no window, nothing to read. The same window opened
# fine on the bar PC on the same version, so whatever went wrong was Karaoke Go's own, and it was gone.
CORNER_HIST_FILE = os.path.join(HERE, "corner-history.json")
CORNER_HIST = []
CORNER_SEEN = {}
try:
    with open(CORNER_HIST_FILE, encoding="utf-8") as f:
        CORNER_HIST[:] = [str(x)[:240] for x in json.load(f)][-40:]
except Exception:
    pass


def corner_note(what, say=True):
    """One line into the game window's history (and the log). Never raises."""
    try:
        CORNER_HIST.append(time.strftime("%b %d %H:%M:%S ") + str(what)[:200])
        del CORNER_HIST[:-40]
        with open(CORNER_HIST_FILE + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(CORNER_HIST, fh)
        os.replace(CORNER_HIST_FILE + ".tmp", CORNER_HIST_FILE)
    except Exception:
        pass
    if say:
        log("game window:", what)


def corner_watch():
    """Called by corner_loop after every look: writes a history line when something about the game window changed.
    Each kind of line is held back so a window that flickers can't push the useful lines out."""
    p, w, now = CORNER_P, dict(CORNER_WIN), time.time()
    alive = p is not None and p.poll() is None
    found = bool(w.get("found"))
    cur = {"on": bool(CORNER.get("on")), "open": alive, "found": found, "title": str(w.get("title") or "") if found else "",
           "above": w.get("above") if found else None, "msg": CORNER_MSG[0] or ""}
    old, opened = CORNER_SEEN, CORNER_OPENED[0]
    since = max(0, int(now - opened)) if opened else 0
    if old.get("cur"):
        was = old["cur"]
        if cur["on"] and was.get("on") and was.get("open") and not alive:
            code = None
            try:
                code = p.poll() if p is not None else None
            except Exception:
                pass
            corner_note("the window closed by itself %d s after it opened%s" % (since, "" if code is None else " (the browser ended with %s)" % code))
        if found and old.get("found_for") != opened:
            old["found_for"], old["title_at"], old["noted"] = opened, now, cur["title"]
            pic, scr, dpi = w.get("pic") or [0, 0, 0, 0], w.get("screen") or [0, 0], w.get("dpi") or [0, 0]
            corner_note('window on screen %d s after opening, showing "%s"%s; picture %dx%d at %d,%d on a %dx%d screen%s' % (
                        since, cur["title"][:90], ", but BEHIND the karaoke page" if cur["above"] is False else "",
                        pic[2], pic[3], pic[0], pic[1], scr[0], scr[1],
                        " (Windows scale %d%%, at sign-in %d%%)" % (round(dpi[1] / 0.96), round(dpi[0] / 0.96)) if dpi[0] and dpi[1] else ""))
        elif found and cur["title"] and cur["title"] != old.get("noted") and now - old.get("title_at", 0) > 8:
            old["title_at"], old["noted"] = now, cur["title"]         # (the last title WRITTEN: one that came and stayed is not lost)
            corner_note('now showing "%s"' % cur["title"][:90])
        scr, laid = w.get("screen"), w.get("laid_for")
        if cur["on"] and found and scr and laid and list(scr) != list(laid) and old.get("size_note") != (tuple(scr), tuple(laid)):
            old["size_note"] = (tuple(scr), tuple(laid))
            corner_note("the screen is now %dx%d; the game is laid out for %dx%d, read when it was turned on (off and on re-reads it)" % (
                        scr[0], scr[1], laid[0], laid[1]))
        elif scr and laid and list(scr) == list(laid):
            old.pop("size_note", None)                     # (the same again: a later change gets its own line)
        if found and was.get("found") and cur["above"] is False and was.get("above") is not False and now - old.get("behind_at", 0) > 60:
            old["behind_at"] = now
            corner_note("the window is BEHIND the karaoke page")
        if cur["msg"] and cur["msg"] != was.get("msg"):
            corner_note("message: " + cur["msg"][:140])
    if cur["on"] and alive and not found and opened and now - opened > 20 and old.get("nowin_for") != opened:
        old["nowin_for"] = opened
        corner_note("no window on screen 20 s after opening (%s)" % (w.get("note") or w.get("err") or "nothing found"))
    old["cur"] = cur


try:
    with open(CORNER_FILE, encoding="utf-8") as f:
        CORNER.update({k: v for k, v in json.load(f).items() if k in CORNER})
    CORNER["big"] = False
    if not isinstance(CORNER.get("favs"), list):
        CORNER["favs"] = []
    if CORNER.get("recipe") == {"dwm": [[2, 1], [38, 1], [33, 1], [34, 0xFFFFFFFE]]}:
        CORNER["recipe"] = None                          # (the basement PC's try-out of Dec 15: it is the standard one now)
except Exception:
    pass


def corner_url():
    u = str(CORNER.get("url") or "").strip()
    return u if u.startswith("https://") else CORNER_SITES.get(CORNER["site"], CORNER_SITES["yttv"])[1]


def corner_view():
    alive = CORNER_P is not None and CORNER_P.poll() is None
    try:
        screen = list(corner_screen()) if os.name == "nt" else [1920, 1080]
    except Exception:
        screen = [1920, 1080]
    return dict(CORNER, ok=True, open=alive, msg=CORNER_MSG[0] or (corner_size_note(screen) if os.name == "nt" else ""),
                laid_for=list(CORNER_SCR[0]) if CORNER_SCR[0] else None, page=corner_url(), title=CORNER_WIN.get("title", ""),
                sites=[{"id": k, "name": v[0]} for k, v in CORNER_SITES.items()], win=dict(CORNER_WIN), screen=screen, v=2,
                sound_look=dict(CORNER_SND.get("last") or {}, all_err=CORNER_SND.get("all_err")),
                recipe=corner_recipe(), soft=corner_soft(), light=bool(HOME and small_pc()), history=list(CORNER_HIST))


def corner_tv():
    """For the TV page: where the game picture sits on it, so the page moves its own cards out from under it (Andrew,
    Dec 15: "Can we move the open mic and song when tv is in that corner maybe under it"). The four edges as shares
    of the screen's WIDTH (the page's "vw" unit, which it uses up and down as well): {"spot", "l", "t", "r", "b"}.
    None when there is no picture in a corner (off, not found yet, or big in the middle)."""
    try:
        pic = CORNER_WIN.get("pic")
        if os.name != "nt" or not CORNER.get("on") or CORNER.get("big") or not CORNER_WIN.get("found") or not pic:
            return None
        sw = float(corner_screen()[0])
        x, y, w, h = pic
        return {"spot": CORNER.get("spot") or "br", "l": round(100 * x / sw, 2), "t": round(100 * y / sw, 2),
                "r": round(100 * (x + w) / sw, 2), "b": round(100 * (y + h) / sw, 2)}
    except Exception:
        return None


def corner_save():
    try:
        with open(CORNER_FILE, "w", encoding="utf-8") as f:
            json.dump(CORNER, f)
    except Exception:
        pass


def procs_psutil(marker):
    """Same as procs_like, read with psutil (a fraction of a second; PowerShell's process list takes many seconds on
    Karaoke Go's Atom and came back empty there, Dec 16: a game window that was switched off stayed open and kept
    playing, and the mute never found the game). None when psutil isn't there."""
    try:
        import psutil
    except Exception:
        return None
    out = set()
    for pr in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if (pr.info["name"] or "").lower() in ("msedge.exe", "chrome.exe") and marker in " ".join(pr.info["cmdline"] or []):
                out.add(pr.info["pid"])
        except Exception:
            continue
    return out


def kill_profile(marker):
    """Close every Edge / Chrome of one browser profile (corner-browser / tv-browser). psutil first, PowerShell if not."""
    pids = procs_psutil(marker)
    if pids is not None:
        import psutil
        for pid in pids:
            try:
                psutil.Process(pid).kill()
            except Exception:
                pass
        return len(pids)
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe' or Name='chrome.exe'\" | "
                    "Where-Object { $_.CommandLine -like '*" + marker + "*' } | "
                    "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"],
                   capture_output=True, timeout=30)
    return -1


def procs_like(marker):
    """Process ids of every Edge / Chrome whose command line has this word in it (its browser profile's folder)."""
    if os.name != "nt":
        return set()
    quick = procs_psutil(marker)
    if quick is not None:
        return quick
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe' or Name='chrome.exe'\" | "
                            "Where-Object { $_.CommandLine -like '*" + marker + "*' } | ForEach-Object { $_.ProcessId }"],
                           capture_output=True, text=True, timeout=25)
        return {int(x) for x in r.stdout.split() if x.strip().isdigit()}
    except Exception as e:
        log("procs_like:", e)
        return set()


def corner_kill():
    """Close the corner window (and any leftover Edge still using its profile, so the next one starts clean)."""
    global CORNER_P
    if CORNER_P is not None and CORNER_P.poll() is None:
        try:
            CORNER_P.terminate()
        except Exception:
            pass
    CORNER_P = None
    CORNER_PIDS.update(at=0.0, pids=set())
    if os.name == "nt":
        try:
            n = kill_profile("corner-browser")
            if n:
                log("corner close: %s browser processes" % n)
        except Exception as e:
            log("corner close:", e)


LOCATION_SITES = ["https://tv.youtube.com:443,*", "https://www.youtube.com:443,*", "https://www.espn.com:443,*",
                  "https://www.peacocktv.com:443,*", "https://www.primevideo.com:443,*", "https://www.netflix.com:443,*"]


def corner_allow_location():
    """Location allowed for the streaming sites in the game window's own browser profile, written into its settings
    file while it is closed. YouTube TV checks where you are (local channels) and kept asking on Karaoke Go (Dec 16:
    "YouTube keep asking me about my location"); the answer to that prompt is now already "allow". Windows' own
    location setting still has to be on for the browser to get a place."""
    path = os.path.join(HERE, "corner-browser", "Default", "Preferences")
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            with open(path, encoding="utf-8") as f:
                pref = json.load(f)
        except (OSError, ValueError):
            pref = {}
        ex = pref.setdefault("profile", {}).setdefault("content_settings", {}).setdefault("exceptions", {})
        geo = ex.setdefault("geolocation", {})
        changed = False
        for site in LOCATION_SITES:
            if (geo.get(site) or {}).get("setting") != 1:
                geo[site] = {"last_modified": "13400000000000000", "setting": 1}
                changed = True
        if changed:
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(pref, f)
            os.replace(path + ".tmp", path)
            log("game window: location allowed for the streaming sites")
    except Exception as e:
        log("corner_allow_location:", e)


def small_pc():
    """Under 6 GB of memory (the old Atom Karaoke Go had 4): the same line apply.ps1 draws."""
    try:
        import psutil
        return psutil.virtual_memory().total < 6e9
    except Exception:
        return False


def corner_soft():
    """True when this site's window opens with Edge's graphics acceleration off. Karaoke Go, Dec 25: Netflix opened
    in the corner and sat on its red loading circle for good, no error code, no sound. Edge plays Netflix through
    PlayReady on the graphics chip; where that path hangs (a known Edge + Netflix trouble; the usual cure is "Use
    graphics acceleration" off) the plain way works: with no GPU Edge offers Widevine and decodes in software, plenty
    for a corner picture. Only the sites listed (config "corner_soft", host fragments): by default Netflix on a
    travelling player, nothing on the bar PC."""
    lst = CFG.get("corner_soft")
    if lst is None:
        lst = ["netflix.com"] if HOME else []
    u = corner_url().lower()
    return any(k and k.lower() in u for k in lst)


GFX = {}


def gfx_look():
    """Once, a minute after start (one PowerShell call, never in a loop): the graphics chip, its driver and Edge's
    version, for /api/info "gfx" and Karaoke Go's report home. A new PC still on Windows' basic display driver is
    the first thing to rule out when a streaming site won't play."""
    time.sleep(60)
    if os.name != "nt":
        return
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-CimInstance Win32_VideoController | ForEach-Object { \"$($_.Name) | driver $($_.DriverVersion) | "
                            "$($_.DriverDate) | $($_.CurrentHorizontalResolution)x$($_.CurrentVerticalResolution)\" }"],
                           capture_output=True, text=True, timeout=60)
        GFX["cards"] = [x.strip() for x in r.stdout.splitlines() if x.strip()][:4]
    except Exception as e:
        GFX["err"] = str(e)[:120]
    try:
        for base in (r"C:\Program Files (x86)\Microsoft\Edge\Application", r"C:\Program Files\Microsoft\Edge\Application"):
            if os.path.isdir(base):
                vers = [d for d in os.listdir(base) if re.match(r"^\d+\.\d+\.\d+\.\d+$", d)]
                if vers:
                    v = max(vers, key=lambda d: [int(x) for x in d.split(".")])
                    GFX["edge"] = v
                    GFX["edge_widevine"] = os.path.isdir(os.path.join(base, v, "WidevineCdm"))
                    break
        GFX["corner_widevine"] = os.path.isdir(os.path.join(HERE, "corner-browser", "WidevineCdm"))
    except Exception as e:
        GFX["edge_err"] = str(e)[:120]


def corner_open():
    global CORNER_P
    if os.name != "nt":
        return
    cands = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", CFG.get("browser"),
             r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    exe = next((c for c in cands if c and os.path.exists(c)), None)
    if not exe:
        CORNER_MSG[0] = "No Edge or Chrome on this PC"
        return
    corner_kill()
    try:
        corner_laid_for()                                  # (read here only if there is none yet: the player just started,
    except Exception:                                      #  or the game was just turned on. See corner_set and CORNER_SCR)
        pass
    corner_allow_location()
    x, y, w, h = corner_rect()
    args = [exe, "--app=" + corner_url(), "--user-data-dir=" + os.path.join(HERE, "corner-browser"),
            "--window-position=%d,%d" % (x, y), "--window-size=%d,%d" % (w, h), "--no-first-run",
            "--no-default-browser-check", "--autoplay-policy=no-user-gesture-required", "--disable-features=Translate",
            "--noerrdialogs", "--disable-session-crashed-bubble", "--hide-crash-restore-bubble"]
    if HOME and small_pc():                            # the old 4 GB Atom only. On the new Karaoke Go (8 GB) Netflix sat on its
        # loading circle while the very same window loads Netflix on the bar PC (checked there Dec 25, 5:55 pm:
        # "Who's watching?", then its home page), so that PC's game window now opens exactly like the bar PC's.
        # Never the two that stop Edge fetching its own pieces (the sites' copy protection comes that way).
        args += [f for f in LIGHT_EDGE if f not in ("--disable-component-update", "--disable-background-networking")]
    if corner_soft():
        args.append("--disable-gpu")
    CORNER_P = subprocess.Popen(args)                  # (sound on/off is done on its sound itself: corner_sound)
    CORNER_OPENED[0] = time.time()
    CORNER_MSG[0] = ""
    CORNER_WIN.clear()
    CORNER_FIT.clear()
    CORNER_DONE[0] = None
    log("corner window opened:", corner_url(), "sound" if CORNER.get("sound") else "muted", "(graphics acceleration off)" if corner_soft() else "")
    corner_note("opening %s, %s %s, %s%s" % (urllib.parse.urlparse(corner_url()).netloc, CORNER.get("spot"), CORNER.get("size"),
                "sound on" if CORNER.get("sound") else "muted", ", graphics acceleration off" if corner_soft() else ""), say=False)


WINAPI = [None]


def win_api():
    """Windows' window functions with their argument types spelled out (so handles and -1 go across right)."""
    if WINAPI[0]:
        WINAPI[0].real_pixels()                            # (every thread that comes through here: see below)
        return WINAPI[0]
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    # REAL pixels, on every thread, whatever Windows' "scale" is and whenever the TV came on.
    # Until v178 this was SetProcessDPIAware() alone, which ties the player to the scale Windows had AT SIGN-IN.
    # Karaoke Go, Dec 31 ("It was super small and karaoke go won't go center screen"): it had signed in with the TV
    # off (1024x768 at 100%), then the 4K TV came on at 300%. From then on Windows handed this player every size
    # divided by 3 (the screen read 1280x720, on Dec 25 it read 3840x2160), EXCEPT the cut that trims the game window
    # to its picture (SetWindowRgn is not rescaled): the window was placed right and then cut to a third of its width
    # and height from its top left corner. Tiny in the corner, and tiny and off to the upper left when made big.
    # "Per-monitor" awareness has no such memory: sizes are the screen's own pixels, the same units the cut uses.
    # Set for the whole player where Windows allows it, and again on each thread that asks (allowed at any time).
    u.dpi_how = []
    try:
        f = u.SetProcessDpiAwarenessContext
        f.restype, f.argtypes = wintypes.BOOL, [ctypes.c_void_p]
        u.dpi_how.append("player: real pixels" if f(ctypes.c_void_p(-4)) else "player: Windows had already fixed its scale")
    except Exception:
        u.dpi_how.append("player: this Windows has no per-screen setting")
    try:
        u.SetProcessDPIAware()                             # (older Windows, or the line above refused: at least this)
    except Exception:
        pass
    try:
        t = u.SetThreadDpiAwarenessContext
        t.restype, t.argtypes = ctypes.c_void_p, [ctypes.c_void_p]

        def real_pixels():
            try:
                return bool(t(ctypes.c_void_p(-4)) or t(ctypes.c_void_p(-3)))     # per-monitor v2, else v1
            except Exception:
                return False
    except Exception:
        def real_pixels():
            return False
    u.real_pixels = real_pixels
    u.dpi_how.append("thread: real pixels" if real_pixels() else "thread: as the player")
    try:
        for name, res, args in (("GetDpiForSystem", wintypes.UINT, []), ("GetDpiForWindow", wintypes.UINT, [wintypes.HWND])):
            fn = getattr(u, name)
            fn.restype, fn.argtypes = res, args
        u.dpi_ok = True
    except Exception:
        u.dpi_ok = False
    H, I, L = wintypes.HWND, ctypes.c_int, ctypes.c_long
    u.ENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, H, wintypes.LPARAM)
    for name, res, args in (
            ("EnumWindows", wintypes.BOOL, [u.ENUMPROC, wintypes.LPARAM]),
            ("GetWindowThreadProcessId", wintypes.DWORD, [H, ctypes.POINTER(wintypes.DWORD)]),
            ("IsWindowVisible", wintypes.BOOL, [H]), ("IsWindow", wintypes.BOOL, [H]), ("IsIconic", wintypes.BOOL, [H]),
            ("GetClassNameW", I, [H, wintypes.LPWSTR, I]), ("GetWindowTextW", I, [H, wintypes.LPWSTR, I]),
            ("GetWindowRect", wintypes.BOOL, [H, ctypes.POINTER(wintypes.RECT)]),
            ("GetWindowLongW", L, [H, I]), ("SetWindowLongW", L, [H, I, L]),
            ("SetWindowLongPtrW", ctypes.c_void_p, [H, I, ctypes.c_void_p]),
            ("GetWindowLongPtrW", ctypes.c_void_p, [H, I]),
            ("SetWindowPos", wintypes.BOOL, [H, H, I, I, I, I, wintypes.UINT]),
            ("ShowWindow", wintypes.BOOL, [H, I]), ("SetForegroundWindow", wintypes.BOOL, [H]),
            ("GetTopWindow", H, [H]), ("GetWindow", H, [H, wintypes.UINT]),
            ("GetSystemMetrics", I, [I]), ("SetCursorPos", wintypes.BOOL, [I, I]),
            ("EnumChildWindows", wintypes.BOOL, [H, u.ENUMPROC, wintypes.LPARAM]),
            ("GetWindowRgnBox", I, [H, ctypes.POINTER(wintypes.RECT)]), ("SetWindowRgn", I, [H, ctypes.c_void_p, wintypes.BOOL]),
            ("mouse_event", None, [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]),
            ("keybd_event", None, [ctypes.c_ubyte, ctypes.c_ubyte, wintypes.DWORD, ctypes.c_size_t])):
        fn = getattr(u, name)
        fn.restype, fn.argtypes = res, args
    for name, res, args in (("GetForegroundWindow", H, []), ("AttachThreadInput", wintypes.BOOL, [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL])):
        fn = getattr(u, name)
        fn.restype, fn.argtypes = res, args
    u.k32 = ctypes.WinDLL("kernel32")
    u.k32.GetCurrentThreadId.restype = wintypes.DWORD
    u.dwm = ctypes.WinDLL("dwmapi")
    for name, args in (("DwmSetWindowAttribute", [H, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]),
                       ("DwmGetWindowAttribute", [H, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]),
                       ("DwmExtendFrameIntoClientArea", [H, ctypes.c_void_p])):
        fn = getattr(u.dwm, name)
        fn.restype, fn.argtypes = L, args
    u.gdi = ctypes.WinDLL("gdi32")
    u.gdi.CreateRectRgn.restype, u.gdi.CreateRectRgn.argtypes = ctypes.c_void_p, [I, I, I, I]
    u.ctypes = ctypes
    u.wintypes = wintypes
    WINAPI[0] = u
    return u


def corner_screen():
    """The screen's size right now."""
    u = win_api()
    return u.GetSystemMetrics(0) or 1920, u.GetSystemMetrics(1) or 1080


# The screen size the game window is LAID OUT for. Read when the game is turned on (corner_set: off -> on, or the On
# button; and once when the player starts with the game already on), then kept: through a change of service or
# link, "make it big", a window that died and was reopened. Andrew, Dec 31, after the tiny-window night: "I think it
# should only check size when I turn it on and by turning it off and on again will check to see if anything
# changed"; and, of On / picking a service / opening a link: "On button" (v182; v181 re-read on all three).
# Until v180 it was read on every look (every 2 s). So a TV that changes
# its size while the game is on no longer moves or resizes the game by itself: the app says so (corner_size_note) and
# off-then-on re-reads it. Everything that is not layout still uses the size right now: the pointer's limits, the
# phone pad's scale, where the TV page moves its cards.
CORNER_SCR = [None]


def corner_laid_for(fresh=False):
    if fresh or not CORNER_SCR[0]:
        CORNER_SCR[0] = tuple(corner_screen())
    return CORNER_SCR[0]


def corner_size_note(live=None):
    """"" when all is well, or the line for the app when the screen is no longer the size the game was laid out for."""
    try:
        laid = CORNER_SCR[0]
        if not (CORNER.get("on") and laid):
            return ""
        live = tuple(live or corner_screen())
        if tuple(laid) == live:
            return ""
        return "The TV's size changed since the game was turned on (%dx%d then, %dx%d now). Turn the game off and on again." % (
            laid[0], laid[1], live[0], live[1])
    except Exception:
        return ""


def corner_rect(size=None):
    """Where the picture goes on the screen: x, y, w, h. `size` = the size the browser really gave, when it wouldn't
    go as small as asked."""
    sw, sh = corner_laid_for() if os.name == "nt" else (1920, 1080)
    w = int(sw * (0.7 if CORNER.get("big") else CORNER_SIZES.get(CORNER.get("size"), 0.33)))
    h = int(w * 9 / 16)
    if size:
        w, h = size
    if CORNER.get("big"):
        return (sw - w) // 2, (sh - h) // 2, w, h
    m = int(sw * 0.015)
    spot = CORNER.get("spot") or "br"
    x = m if spot[1] == "l" else sw - w - m
    y = m if spot[0] == "t" else sh - h - m
    return x, y, w, h


def content_rect(hwnd):
    """The part of an Edge window that is the web page itself (no title bar, no borders): (left, top, right, bottom)
    on the screen, or None. Edge keeps a child window exactly over the page."""
    u = win_api()
    ctypes, wintypes = u.ctypes, u.wintypes
    best = []

    def each(h, _):
        try:
            cls = ctypes.create_unicode_buffer(80)
            u.GetClassNameW(h, cls, 80)
            if cls.value == "Chrome_RenderWidgetHostHWND" and u.IsWindowVisible(h):
                r = wintypes.RECT()
                u.GetWindowRect(h, ctypes.byref(r))
                best.append(((r.right - r.left) * (r.bottom - r.top), (r.left, r.top, r.right, r.bottom)))
        except Exception:
            pass
        return True
    cb = u.ENUMPROC(each)
    u.EnumChildWindows(hwnd, cb, 0)
    best = [x for x in best if x[0] > 0]
    return max(best)[1] if best else None


def browser_windows():
    """Every Edge / Chrome window on the screen: [{"hwnd", "pid", "title", "area"}], front one first."""
    u = win_api()
    ctypes, wintypes = u.ctypes, u.wintypes
    out = []

    def each(hwnd, _):
        try:
            if not u.IsWindowVisible(hwnd):
                return True
            cls = ctypes.create_unicode_buffer(80)
            u.GetClassNameW(hwnd, cls, 80)
            if not cls.value.startswith("Chrome_WidgetWin_1"):
                return True
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            t = ctypes.create_unicode_buffer(300)
            u.GetWindowTextW(hwnd, t, 300)
            r = wintypes.RECT()
            u.GetWindowRect(hwnd, ctypes.byref(r))
            out.append({"hwnd": hwnd, "pid": pid.value, "title": t.value, "area": max(0, r.right - r.left) * max(0, r.bottom - r.top)})
        except Exception:
            pass
        return True
    cb = u.ENUMPROC(each)
    u.EnumWindows(cb, 0)
    return out


def corner_pids():
    """The corner browser's processes: the one that was started, and (asked of Windows at most every 20 seconds, only
    while its window can't be found) any other Edge using the corner's profile, in case Edge handed over to one."""
    pids = set(CORNER_PIDS["pids"])
    if CORNER_P is not None:
        pids.add(CORNER_P.pid)
    return pids


def corner_window(wins):
    pids = corner_pids()
    mine = [w for w in wins if w["pid"] in pids and w["area"] > 2000]
    if not mine and time.time() - CORNER_OPENED[0] > 5 and time.time() - CORNER_PIDS["at"] > 20:
        CORNER_PIDS.update(at=time.time(), pids=procs_like("corner-browser"))
        pids = corner_pids()
        mine = [w for w in wins if w["pid"] in pids and w["area"] > 2000]
    return max(mine, key=lambda w: w["area"]) if mine else None


def kiosk_window(wins):
    """The TV page's own window (tv.html's title is "Bar Karaoke")."""
    pids = corner_pids()
    them = [w for w in wins if w["pid"] not in pids and w["title"].startswith("Bar Karaoke")]
    if not them and TVP is not None and TVP.poll() is None:
        them = [w for w in wins if w["pid"] == TVP.pid]
    return max(them, key=lambda w: w["area"]) if them else None


# How the window is dressed, as settings rather than code, so it can be tuned on the real PC from afar (a browser on
# the PC itself: POST /api/corner/recipe) without sending a new version each time:
#   dwm      [[attribute, value], ...] for DwmSetWindowAttribute. v129 on the real PC: the cut took Edge's own drawing
#            away, but WINDOWS still painted the title bar's background and a border around the window, outside the
#            cut. Worked out on the real PC (Dec 15, v130, looking at /api/corner/shot after each try):
#              2=1   Windows' own frame drawing off for this window (without it a pale title strip stays on top)
#              38=1  no backdrop behind the window (without it the WHOLE window rectangle is painted pale)
#              33=1  square corners, 34=0xFFFFFFFE no border line
#            All four together give a clean picture with nothing around it.
#   margins  [left, right, top, bottom] for DwmExtendFrameIntoClientArea (None = leave it)
#   strip    take the title-bar and resize-border styles off the window
#   cut      cut the window to the web page inside it
#   pad      [left, top, right, bottom] more pixels to cut off the page itself
#   refocus  give the keyboard back to the TV page when the game window has it (else Windows shows its taskbar on
#            the TV: seen in 129's first look)
CORNER_RECIPE = {"dwm": [[2, 1], [38, 1], [33, 1], [34, 0xFFFFFFFE]], "margins": None, "strip": False, "cut": True,
                 "pad": [0, 0, 0, 0], "refocus": True}
CORNER_DONE = [None]                                     # the (window, recipe) that was last dressed
CORNER_DWM = []                                          # what Windows answered to each "dwm" line (0 = fine)


def corner_recipe():
    r = dict(CORNER_RECIPE)
    if isinstance(CORNER.get("recipe"), dict):
        r.update({k: v for k, v in CORNER["recipe"].items() if k in CORNER_RECIPE})
    return r


def to_front(hwnd):
    """Give a window the keyboard (Windows only lets the program in front do that, so borrow its say-so)."""
    u = win_api()
    fg = u.GetForegroundWindow()
    if fg == hwnd:
        return True
    me = u.k32.GetCurrentThreadId()
    other = u.GetWindowThreadProcessId(fg, None) if fg else 0
    if other and other != me:
        u.AttachThreadInput(me, other, True)
    ok = bool(u.SetForegroundWindow(hwnd))
    if other and other != me:
        u.AttachThreadInput(me, other, False)
    return ok


def corner_dress(hwnd, rec):
    """The once-per-window part of the recipe (Windows' frame drawing, styles). Answers what Windows said."""
    u = win_api()
    ctypes = u.ctypes
    out = []
    for attr, val in rec.get("dwm") or []:
        v = ctypes.c_uint(int(val) & 0xFFFFFFFF)
        out.append([int(attr), u.dwm.DwmSetWindowAttribute(hwnd, int(attr), ctypes.byref(v), 4) & 0xFFFFFFFF])
    if rec.get("margins") is not None:
        m = (ctypes.c_int * 4)(*[int(x) for x in rec["margins"]])
        out.append(["margins", u.dwm.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(m)) & 0xFFFFFFFF])
    if rec.get("strip"):
        style = u.GetWindowLongW(hwnd, -16) & 0xFFFFFFFF
        new = style & ~(0x00C00000 | 0x00040000) & 0xFFFFFFFF
        if new != style:
            u.SetWindowLongW(hwnd, -16, new - (1 << 32) if new & 0x80000000 else new)
            u.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)   # just "the frame changed"
            out.append(["strip", 0])
    return out


def corner_place(activate=False):
    """The picture into its corner (or big in the middle), cut to the web page, on top of the TV page. Only touches
    the window when something is off, so it can run every couple of seconds. True = the window was found."""
    u = win_api()
    ctypes, wintypes = u.ctypes, u.wintypes
    d = {"at": time.strftime("%H:%M:%S"), "found": False}
    wins = browser_windows()
    me = corner_window(wins)
    if not me:
        d["note"] = "no window yet (%d browser windows on screen)" % len(wins)
        CORNER_WIN.clear()
        CORNER_WIN.update(d)
        return False
    hwnd = me["hwnd"]
    kiosk = kiosk_window(wins)
    order = [w["hwnd"] for w in wins]

    def above():
        if not kiosk:
            return True
        now = [w["hwnd"] for w in browser_windows()]
        return hwnd in now and (kiosk["hwnd"] not in now or now.index(hwnd) < now.index(kiosk["hwnd"]))

    def rect_of(h):
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        return r.left, r.top, r.right, r.bottom
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, 4)                              # it was minimised: show it again, without taking the keyboard
        d["restored"] = True
    rec = corner_recipe()
    key = (hwnd, json.dumps(rec, sort_keys=True))
    if CORNER_DONE[0] != key:
        CORNER_DONE[0] = key
        CORNER_DWM[:] = corner_dress(hwnd, rec)
    x, y, w, h = corner_rect()
    ask = (w, h)
    fit = CORNER_FIT.get(ask)                              # the browser wouldn't take this size: what it gave instead
    tx, ty, tw, th = corner_rect(fit) if fit else (x, y, w, h)
    wr = rect_of(hwnd)
    cr = content_rect(hwnd)
    ins = None                                             # how far the web page sits inside the window: left, top, right, bottom
    if cr:
        ins = (cr[0] - wr[0], cr[1] - wr[1], wr[2] - cr[2], wr[3] - cr[3])
        if not (0 <= ins[0] <= 40 and 0 <= ins[1] <= 300 and 0 <= ins[2] <= 40 and 0 <= ins[3] <= 40):
            ins = None
    pad = [int(v) for v in (rec.get("pad") or [0, 0, 0, 0])][:4] if ins else [0, 0, 0, 0]
    il, it, ir, ib = [a + b for a, b in zip(ins or (0, 0, 0, 0), pad)]
    pic = (wr[0] + il, wr[1] + it, wr[2] - wr[0] - il - ir, wr[3] - wr[1] - it - ib)      # where the picture is now
    top = bool(u.GetWindowLongW(hwnd, -20) & 0x8)
    was_above = not kiosk or order.index(hwnd) < order.index(kiosk["hwnd"])
    d.update(found=True, title=me["title"][:80], ins=list(ins) if ins else None,
             was={"pic": list(pic), "top": top, "above": was_above}, want=[tx, ty, tw, th], kiosk=bool(kiosk),
             kiosk_top=bool(kiosk and u.GetWindowLongW(kiosk["hwnd"], -20) & 0x8))
    if pic != (tx, ty, tw, th) or not top or not was_above or activate:
        flags = 0x0040 | (0 if activate else 0x0010)       # SHOWWINDOW | (NOACTIVATE)
        aw, ah = w + il + ir, h + it + ib                  # always ask for the size that is wanted
        ok = u.SetWindowPos(hwnd, -1, tx - il, ty - it, aw, ah, flags)   # -1 = always on top
        d["moved"] = bool(ok)
        if not ok:
            d["err"] = ctypes.get_last_error()
        wr = rect_of(hwnd)
        got = (wr[2] - wr[0] - il - ir, wr[3] - wr[1] - it - ib)
        if (wr[2] - wr[0], wr[3] - wr[1]) != (aw, ah) and got[0] > 50 and got[1] > 50:
            CORNER_FIT[ask] = got                          # the browser has a smallest size: keep it, in the same corner
            tx, ty, tw, th = corner_rect(got)
            u.SetWindowPos(hwnd, -1, tx - il, ty - it, 0, 0, 0x0001 | 0x0010)      # NOSIZE | NOACTIVATE
            wr = rect_of(hwnd)
        elif ok:
            CORNER_FIT.pop(ask, None)
            tx, ty, tw, th = x, y, w, h
        if activate:
            u.SetForegroundWindow(hwnd)
            u.SetCursorPos(tx + tw // 2, ty + th // 2)     # the mouse pointer into it (the TV page hides it)
            pointer_wake(25)                               # (and our own arrow, on a PC with no mouse)
        if kiosk and not above():
            # the TV page's window still sits above it: tie the game window to it (an owned window is always in
            # front of its owner), then put it on top again
            u.SetWindowLongPtrW(hwnd, -8, kiosk["hwnd"])
            u.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
            d["tied"] = True
    # cut the window to the web page (or take the cut away when the page inside can't be found)
    box = wintypes.RECT()
    has = u.GetWindowRgnBox(hwnd, ctypes.byref(box)) not in (0, None)
    if ins and rec.get("cut"):
        cut = (il, it, wr[2] - wr[0] - ir, wr[3] - wr[1] - ib)
        if not has or (box.left, box.top, box.right, box.bottom) != cut:
            u.SetWindowRgn(hwnd, u.gdi.CreateRectRgn(*cut), True)
            d["cut"] = list(cut)
    elif has:
        u.SetWindowRgn(hwnd, None, True)
        d["cut"] = None
    d["pic"] = [wr[0] + il, wr[1] + it, wr[2] - wr[0] - il - ir, wr[3] - wr[1] - it - ib]
    d["fit"] = list(CORNER_FIT[ask]) if ask in CORNER_FIT else None
    if rec.get("refocus") and kiosk and not CORNER.get("big") and not activate and u.GetForegroundWindow() == hwnd:
        d["refocus"] = to_front(kiosk["hwnd"])             # the TV page gets the keyboard back (and the taskbar goes away)
    efb = wintypes.RECT()
    u.dwm.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(efb), 16)
    d.update(win=list(wr), frame=[efb.left, efb.top, efb.right, efb.bottom], dwm=list(CORNER_DWM), rgn=bool(has or d.get("cut")),
             style="%08X" % (u.GetWindowLongW(hwnd, -16) & 0xFFFFFFFF), ex="%08X" % (u.GetWindowLongW(hwnd, -20) & 0xFFFFFFFF),
             front=u.GetForegroundWindow() == hwnd)
    d["above"] = above()
    d["top"] = bool(u.GetWindowLongW(hwnd, -20) & 0x8)
    try:                                                   # Windows' scale at sign-in and the game window's own (96 = 100%):
        d["screen"] = list(corner_screen())                # when they differ, sizes used to come out wrong (see win_api)
        d["laid_for"] = list(CORNER_SCR[0]) if CORNER_SCR[0] else None
        d["dpi"] = [u.GetDpiForSystem(), u.GetDpiForWindow(hwnd)] if u.dpi_ok else None
        d["px"] = list(u.dpi_how)
    except Exception:
        pass
    if any(d.get(k) != CORNER_WIN.get(k) for k in ("above", "found", "pic", "ins")) or d.get("err"):
        log("corner window:", json.dumps(d))
    CORNER_WIN.clear()
    CORNER_WIN.update(d)
    return True


def corner_shot(zoom=False):
    """A picture of this PC's screen as PNG bytes (shrunk; zoom = full size around the game window), to check from
    afar how the game window looks. Only handed to a browser on this PC itself."""
    import io
    from PIL import ImageGrab
    win_api()
    img = ImageGrab.grab()
    pic = CORNER_WIN.get("pic")
    if zoom and pic:
        x, y, w, h = pic
        img = img.crop((max(0, x - 60), max(0, y - 80), min(img.width, x + w + 60), min(img.height, y + h + 60)))
    else:
        img.thumbnail((1280, 720))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


CORNER_KEYS = {"esc": 0x1B, "enter": 0x0D, "space": 0x20, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
               "tab": 0x09, "back": 0x08, "f": 0x46, "m": 0x4D}


REMOTE_KEYS = dict(CORNER_KEYS, **{"del": 0x2E, "home": 0x24, "end": 0x23, "pgup": 0x21, "pgdn": 0x22, "f11": 0x7A,
                                    "volup": 0xAF, "voldn": 0xAE, "mute": 0xAD, "win": 0x5B})
REMOTE_COMBOS = {"alttab": (0x12, 0x09), "close": (0x12, 0x73), "copy": (0x11, 0x43), "paste": (0x11, 0x56),
                 "all": (0x11, 0x41), "find": (0x11, 0x46), "reload": (0x11, 0x52), "desktop": (0x5B, 0x44)}


def type_text(text):
    """Types text into whatever has the keyboard, letter by letter, as if typed (any letters, emoji too)."""
    u = win_api()
    ctypes, wintypes = u.ctypes, u.wintypes

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class MOUSEINPUT(ctypes.Structure):                    # (only so the union is the right size)
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _U)]
    send = ctypes.windll.user32.SendInput
    send.argtypes = [wintypes.UINT, ctypes.c_void_p, ctypes.c_int]
    units = text.encode("utf-16-le")
    codes = [int.from_bytes(units[i:i + 2], "little") for i in range(0, len(units), 2)]
    for c in codes:
        if c in (10, 13):                                  # a new line = Enter
            u.keybd_event(0x0D, 0, 0, 0)
            u.keybd_event(0x0D, 0, 2, 0)
            continue
        arr = (INPUT * 2)()
        for i, flags in enumerate((0x0004, 0x0004 | 0x0002)):   # KEYEVENTF_UNICODE, then key up
            arr[i].type = 1
            arr[i].u.ki = KEYBDINPUT(0, c, flags, 0, 0)
        send(2, ctypes.byref(arr), ctypes.sizeof(INPUT))
        time.sleep(0.004)


# ---- our own mouse pointer, for a PC with no mouse plugged in ----
# Windows draws no pointer at all when no mouse is attached. The phone pad still moves it and clicks (SetCursorPos and
# mouse_event work), but nothing shows where it is. Andrew, Dec 31, Karaoke Go at the cottage with no USB mouse:
# "Karaoke go has no mouse" ... "It like recognize it but can't see it" (he had made ESPN big to pick a game). On
# Dec 17 the same thing was answered with "keep a USB mouse plugged in" (he turned down Windows' Mouse Keys setting);
# the PC that travels is the one that ends up without one.
# So the player draws an arrow itself: two small plain windows shaped like an arrow (black, and a smaller white one
# on it), always on top, never taking the keyboard, placed ONE PIXEL down and right of the real pointer so the click
# always lands on what is under the pointer and never on the arrow. Shown while the pad is in use (and for a while
# after the game is made big). At home: only when Windows is not showing a pointer of its own (it says it shows none,
# or it says no mouse is installed). On a travelling player: always while the pad is in use, because whether Windows
# admits to showing none on a PC without a mouse could not be checked from afar, and two arrows side by side on the
# rare night it has a mouse is the smaller harm. Setting "own_pointer": false = never, "always" = as a traveller.
# No Windows setting changes. Plain windows with a region, not see-through ones, so a screenshot
# (/api/corner/shot) shows them too.
POINTER = {"until": 0.0, "force": 0.0, "state": "not started", "flags": None, "mouse": None, "shown": False, "size": 0}


def pointer_wake(secs=15, force=False):
    """The pad was used (or the game was just made big): our arrow may show for this long. force = show it even where
    Windows draws its own (to look at it on a PC that has a mouse)."""
    POINTER["until"] = max(POINTER["until"], time.time() + secs)
    if force:
        POINTER["force"] = time.time() + secs


def pointer_loop():
    if os.name != "nt" or CFG.get("own_pointer", True) is False:
        POINTER["state"] = "off"
        return
    try:
        u = win_api()
        ctypes, wintypes = u.ctypes, u.wintypes
        user = ctypes.WinDLL("user32", use_last_error=True)    # (its own copy: its own descriptions of the calls)
        gdi = ctypes.WinDLL("gdi32", use_last_error=True)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        HWND, HANDLE, I, UINT, DWORD = wintypes.HWND, wintypes.HANDLE, ctypes.c_int, wintypes.UINT, wintypes.DWORD

        class WNDCLASS(ctypes.Structure):
            _fields_ = [("style", UINT), ("lpfnWndProc", ctypes.c_void_p), ("cbClsExtra", I), ("cbWndExtra", I),
                        ("hInstance", HANDLE), ("hIcon", HANDLE), ("hCursor", HANDLE), ("hbrBackground", HANDLE),
                        ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]

        class CURSORINFO(ctypes.Structure):
            _fields_ = [("cbSize", DWORD), ("flags", DWORD), ("hCursor", HANDLE), ("pt", wintypes.POINT)]

        for lib, name, res, args in (
                (k32, "GetModuleHandleW", HANDLE, [wintypes.LPCWSTR]),
                (gdi, "CreateSolidBrush", HANDLE, [DWORD]),
                (gdi, "CreatePolygonRgn", HANDLE, [ctypes.POINTER(wintypes.POINT), I, I]),
                (user, "RegisterClassW", wintypes.ATOM, [ctypes.POINTER(WNDCLASS)]),
                (user, "CreateWindowExW", HWND, [DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, DWORD, I, I, I, I, HWND, HANDLE, HANDLE, ctypes.c_void_p]),
                (user, "SetWindowRgn", I, [HWND, HANDLE, wintypes.BOOL]),
                (user, "SetWindowPos", wintypes.BOOL, [HWND, HWND, I, I, I, I, UINT]),
                (user, "ShowWindow", wintypes.BOOL, [HWND, I]),
                (user, "GetCursorInfo", wintypes.BOOL, [ctypes.POINTER(CURSORINFO)]),
                (user, "GetSystemMetrics", I, [I]),
                (user, "PeekMessageW", wintypes.BOOL, [ctypes.POINTER(wintypes.MSG), HWND, UINT, UINT, UINT]),
                (user, "TranslateMessage", wintypes.BOOL, [ctypes.POINTER(wintypes.MSG)]),
                (user, "DispatchMessageW", ctypes.c_ssize_t, [ctypes.POINTER(wintypes.MSG)])):
            fn = getattr(lib, name)
            fn.restype, fn.argtypes = res, args
        inst = k32.GetModuleHandleW(None)
        defproc = ctypes.cast(user.DefWindowProcW, ctypes.c_void_p).value    # Windows' own window procedure: it fills
        size = max(24, min(96, user.GetSystemMetrics(1) // 36))             # the window with the class's colour
        POINTER["size"] = size
        # the arrow, in shares of its size: tip, bottom left, the notch, the right corner
        shape = ((0.0, 0.0), (0.0, 1.0), (0.29, 0.71), (0.72, 0.72))
        inner = tuple((0.085 + x * 0.66, 0.20 + y * 0.66) for x, y in shape)   # the white one: the same, smaller, inside
        wins = []
        for cls, colour, pts in (("BarKaraokePointerK", 0x00000000, shape), ("BarKaraokePointerW", 0x00FFFFFF, inner)):
            wc = WNDCLASS()
            wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = defproc, inst, cls
            wc.hbrBackground = gdi.CreateSolidBrush(colour)
            if not user.RegisterClassW(ctypes.byref(wc)) and ctypes.get_last_error() != 1410:    # (1410: it exists already)
                raise OSError("RegisterClass %s: error %s" % (cls, ctypes.get_last_error()))
            hwnd = user.CreateWindowExW(0x00000008 | 0x00000080 | 0x08000000, cls, "", 0x80000000,   # topmost, no taskbar
                                        0, 0, size, size, None, None, inst, None)                    # button, never active; a popup
            if not hwnd:
                raise OSError("CreateWindow %s: error %s" % (cls, ctypes.get_last_error()))
            arr = (wintypes.POINT * len(pts))(*[wintypes.POINT(int(round(x * size)), int(round(y * size))) for x, y in pts])
            user.SetWindowRgn(hwnd, gdi.CreatePolygonRgn(arr, len(pts), 2), True)                  # (2 = WINDING)
            wins.append(hwnd)
        POINTER["state"] = "ready"
        log("our own mouse pointer is ready (shown when the pad is used and Windows shows none), size", size)
        msg, ci, top, shown = wintypes.MSG(), CURSORINFO(), HWND(-1), False
        while True:
            u.real_pixels()
            while user.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):       # (these windows' own housekeeping)
                user.TranslateMessage(ctypes.byref(msg))
                user.DispatchMessageW(ctypes.byref(msg))
            now = time.time()
            ci.cbSize = ctypes.sizeof(CURSORINFO)
            got = bool(user.GetCursorInfo(ctypes.byref(ci)))
            POINTER["flags"] = int(ci.flags) if got else None               # 0 = Windows shows no pointer, 1 = it does
            POINTER["mouse"] = bool(user.GetSystemMetrics(19))              # does Windows say a mouse is installed
            none_of_its_own = not (ci.flags & 1) or not POINTER["mouse"]
            always = bool(HOME) or CFG.get("own_pointer") == "always"
            want = got and now < POINTER["until"] and (none_of_its_own or always or now < POINTER["force"])
            if want:
                for hwnd in wins:                                           # black, then white on it; both above the game
                    user.SetWindowPos(hwnd, top, ci.pt.x + 1, ci.pt.y + 1, 0, 0, 0x0001 | 0x0010 | 0x0040)   # NOSIZE | NOACTIVATE | SHOW
                shown = True
            elif shown:
                for hwnd in wins:
                    user.ShowWindow(hwnd, 0)
                shown = False
            POINTER["shown"] = shown
            time.sleep(0.03 if now < POINTER["until"] + 2 else 0.1)
    except Exception as e:
        POINTER["state"] = "failed: " + str(e)[:140]
        log("our own mouse pointer could not start:", e)


def pointer_view():
    """For reading from afar: is Windows showing a pointer, is ours ready, is ours on screen now."""
    return {"ours": POINTER["state"], "windows_shows_one": None if POINTER["flags"] is None else bool(POINTER["flags"] & 1),
            "windows_says_mouse": POINTER["mouse"], "ours_on_screen": POINTER["shown"], "size": POINTER["size"]}


def remote_input(j):
    """The phone or iPad as this PC's mouse and keyboard (the /remote page; and the game window's pad).
    {"dx", "dy"} move, {"click": "left" / "right" / "double"}, {"scroll": +/- notches}, {"hscroll": +/-},
    {"key": one of REMOTE_KEYS}, {"combo": one of REMOTE_COMBOS}, {"text": "…", "enter": true}."""
    if os.name != "nt":
        return {"ok": False, "error": "Only on the Windows karaoke PC"}
    u = win_api()
    ctypes, wintypes = u.ctypes, u.wintypes
    pt = wintypes.POINT()
    try:
        if any(j.get(k) for k in ("dx", "dy", "click", "scroll", "hscroll")) or j.get("pointer"):
            pointer_wake(force=j.get("pointer") == "show")     # our own arrow, where Windows draws none (see POINTER)
        dx, dy = int(float(j.get("dx") or 0)), int(float(j.get("dy") or 0))
        if dx or dy:
            # Moved by setting the pointer's place outright (mouse_event's relative moves went nowhere on the real
            # PC, Dec 15), kept on the screen
            ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
            sw, sh = corner_screen()
            nx = max(0, min(sw - 1, pt.x + max(-600, min(600, dx))))
            ny = max(0, min(sh - 1, pt.y + max(-600, min(600, dy))))
            u.SetCursorPos(nx, ny)
        c = j.get("click")
        if c in ("left", "right", "double"):
            down, up = (0x0008, 0x0010) if c == "right" else (0x0002, 0x0004)
            for _ in range(2 if c == "double" else 1):
                u.mouse_event(down, 0, 0, 0, 0)
                u.mouse_event(up, 0, 0, 0, 0)
        if j.get("scroll"):
            u.mouse_event(0x0800, 0, 0, int(max(-10, min(10, float(j["scroll"]))) * 120) & 0xFFFFFFFF, 0)
        if j.get("hscroll"):
            u.mouse_event(0x1000, 0, 0, int(max(-10, min(10, float(j["hscroll"]))) * 120) & 0xFFFFFFFF, 0)
        vk = REMOTE_KEYS.get(str(j.get("key") or ""))
        if vk:
            u.keybd_event(vk, 0, 0, 0)
            u.keybd_event(vk, 0, 2, 0)
        combo = REMOTE_COMBOS.get(str(j.get("combo") or ""))
        if combo:
            for k in combo:
                u.keybd_event(k, 0, 0, 0)
            for k in reversed(combo):
                u.keybd_event(k, 0, 2, 0)
        t = str(j.get("text") or "")[:500]
        if t:
            type_text(t)
        if j.get("enter"):
            u.keybd_event(0x0D, 0, 0, 0)
            u.keybd_event(0x0D, 0, 2, 0)
    except Exception as e:
        return {"ok": False, "error": str(e)[:120]}
    try:
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    except Exception:
        pass
    return {"ok": True, "at": [pt.x, pt.y], "pointer": pointer_view()}    # where the pointer is now (to check from afar)


def corner_input(j):
    """The game window's pad in the ticker app (now the same as the /remote page: no longer only while big)."""
    return remote_input(j)


CORNER_SND = {"pids_at": 0.0}


def corner_family():
    """Every process the corner browser started (children, grandchildren…), by parent process id. Karaoke Go, Dec 16
    12:44 am: the corner said muted but the game was heard: not every Edge / Chrome sound helper carries the profile
    folder on its command line (procs_like finds those only), but it is always one of the corner browser's family."""
    if os.name != "nt" or CORNER_P is None:
        return set()
    try:
        import psutil                                        # (quick way: the processes started under the corner browser)
        fam = {CORNER_P.pid}
        for root in [CORNER_P.pid] + list(CORNER_PIDS.get("pids") or []):
            try:
                fam |= {c.pid for c in psutil.Process(root).children(recursive=True)} | {root}
            except Exception:
                pass
        return fam
    except ImportError:
        pass
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe' or Name='chrome.exe'\" | "
                            "ForEach-Object { \"$($_.ProcessId) $($_.ParentProcessId)\" }"],
                           capture_output=True, text=True, timeout=25)
        kids = {}
        for line in r.stdout.splitlines():
            a = line.split()
            if len(a) == 2 and a[0].isdigit() and a[1].isdigit():
                kids.setdefault(int(a[1]), []).append(int(a[0]))
        fam, todo = set(), [CORNER_P.pid] + list(CORNER_PIDS.get("pids") or [])
        while todo:
            x = todo.pop()
            if x in fam:
                continue
            fam.add(x)
            todo.extend(kids.get(x, []))
        return fam
    except Exception as e:
        log("corner_family:", e)
        return set()


class _Ses:
    def __init__(self, pid, name, vol, dev):
        self.Process = types_ns(pid=pid) if pid else None
        self.name, self.SimpleAudioVolume, self.dev = name, vol, dev


def types_ns(**k):
    import types
    return types.SimpleNamespace(**k)


def proc_name(pid):
    try:
        import psutil
        return psutil.Process(pid).name().lower()
    except Exception:
        return ""


def sound_sessions():
    """Every program's sound session on EVERY sound output, not only the default one (pycaw's GetAllSessions looks at
    the default output only. Karaoke Go, Dec 16 1:27 am: the game was heard while "muted" and no session of it was
    found: its sound likely goes to an output other than the one Windows calls default)."""
    out = []
    try:
        import comtypes
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import IMMDeviceEnumerator, IAudioSessionManager2, IAudioSessionControl2, ISimpleAudioVolume
        from pycaw.constants import CLSID_MMDeviceEnumerator
        en = comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER)
        coll = en.EnumAudioEndpoints(0, 1)                     # render outputs that are active
        for i in range(coll.GetCount()):
            dev = coll.Item(i)
            try:
                did = str(dev.GetId())
                mgr = dev.Activate(IAudioSessionManager2._iid_, CLSCTX_ALL, None).QueryInterface(IAudioSessionManager2)
                se = mgr.GetSessionEnumerator()
                for k in range(se.GetCount()):
                    try:
                        ctl = se.GetSession(k).QueryInterface(IAudioSessionControl2)
                        pid = int(ctl.GetProcessId())
                        out.append(_Ses(pid, proc_name(pid) if pid else "", ctl.QueryInterface(ISimpleAudioVolume), did))
                    except Exception:
                        continue
            except Exception:
                continue
        if out:
            return out
    except Exception as e:
        CORNER_SND["all_err"] = str(e)[:160]
    from pycaw.utils import AudioUtilities                     # (the old way: the default output only)
    for ses in AudioUtilities.GetAllSessions():
        pr = ses.Process
        out.append(_Ses(pr.pid if pr else 0, (pr.name().lower() if pr else ""), ses.SimpleAudioVolume, "default"))
    return out


PROFILE_OF = {}                                           # pid -> "corner" / "tv" / "" (cached; a pid's profile never changes)


def browser_profile(pid):
    """Which of our two browsers a sound helper belongs to: "corner" (the game window), "tv" (the TV page) or "".
    Read straight from the process and its parents with psutil: its own command line, or a parent's, names the
    profile folder. Karaoke Go, Dec 16 11:46 am: the game was still heard while muted; Windows listed two Edge sound
    sessions, but the PowerShell process lookups (slow on the Atom) had found none of the game's processes, so
    nothing was muted. This needs no PowerShell."""
    if pid in PROFILE_OF:
        return PROFILE_OF[pid]
    kind = ""
    try:
        import psutil
        pr = psutil.Process(pid)
        for p in [pr] + pr.parents():
            try:
                cl = " ".join(p.cmdline()).lower()
            except Exception:
                continue
            if "corner-browser" in cl:
                kind = "corner"
                break
            if "tv-browser" in cl:
                kind = "tv"
                break
    except Exception:
        return ""                                            # (not cached: try again next round)
    PROFILE_OF[pid] = kind
    return kind


def corner_sound():
    """The game window's sound on or off without touching the page (Andrew, Dec 15: "Game mute and game unmute reset
    game on corner": v126-139 reopened the window with/without --mute-audio). Windows keeps a sound "session" per
    program; Edge plays through a helper process that also carries the corner's profile folder on its command line,
    so every session of a process using corner-browser is muted / unmuted. A session only exists once the page has
    made a sound, so this runs every couple of seconds (corner_loop). Reports "snd" in /api/corner's win.

    v142: and the TV page's own browser is never left muted. Andrew, 12:13 am Dec 16, right after the PC restarted
    its player for 141: "I have game sound but not karaoke ... was working on v140". Likely cause (not seen on the
    PC): Windows REMEMBERS a mute per program, and the game window and the TV page are both msedge.exe, so the mute
    set on the game came back on the TV page's fresh session after the restart, where nothing ever undid it. So
    every Edge / Chrome session that is NOT the game's gets its mute taken off ("freed")."""
    if os.name != "nt" and not CORNER_SND.get("test"):
        return
    on = bool(CORNER.get("on"))
    if on and time.time() - CORNER_SND["pids_at"] > (90 if HOME else 30):   # (asking Windows for processes: seconds of the Atom's time)
        CORNER_SND["pids_at"] = time.time()
        CORNER_PIDS.update(at=time.time(), pids=procs_like("corner-browser") | corner_family())
    pids = corner_pids() if on else set()
    want_mute = not CORNER.get("sound")
    n = changed = freed = 0
    others = []
    try:
        import comtypes
        comtypes.CoInitialize()
        seen = []
        for ses in sound_sessions():
            try:
                pr = ses.Process
                if not pr:
                    continue
                prof = browser_profile(pr.pid) if ses.name in ("msedge.exe", "chrome.exe") else ""
                seen.append([pr.pid, ses.name, ses.dev[:24], prof])
                if prof == "tv":                                # the TV page's sound: never left muted
                    if ses.SimpleAudioVolume.GetMute():
                        ses.SimpleAudioVolume.SetMute(0, None)
                        freed += 1
                    continue
                if prof == "corner" or pr.pid in pids:
                    n += 1
                    vol = ses.SimpleAudioVolume
                    if bool(vol.GetMute()) != want_mute:
                        vol.SetMute(1 if want_mute else 0, None)
                        changed += 1
                elif ses.name in ("msedge.exe", "chrome.exe") and not prof and ses.SimpleAudioVolume.GetMute():
                    others.append(ses)
            except Exception:
                pass
        if others and on and time.time() - CORNER_SND["pids_at"] > (30 if HOME else 5):
            # a muted browser that isn't known as the game's: ask Windows again before touching it (the game's sound
            # helper may have started since the last look); it is dealt with on the next round
            CORNER_SND["pids_at"] = time.time()
            CORNER_PIDS.update(at=time.time(), pids=procs_like("corner-browser") | corner_family())
        elif others and (not on or time.time() - CORNER_SND["pids_at"] > 1):
            for ses in others:
                try:
                    if ses.Process.pid not in corner_pids() or not on:
                        ses.SimpleAudioVolume.SetMute(0, None)
                        freed += 1
                except Exception:
                    pass
            if freed:
                log("sound: the TV page's browser was muted in Windows' own mixer (%d); un-muted" % freed)
    except Exception as e:
        CORNER_WIN["snd_err"] = str(e)[:120]
    CORNER_SND["freed"] = CORNER_SND.get("freed", 0) + freed
    CORNER_WIN["snd"] = {"sessions": n, "changed": changed, "muted": want_mute, "freed": CORNER_SND["freed"]}
    try:
        CORNER_SND["last"] = {"at": time.strftime("%H:%M:%S"), "snd": CORNER_WIN["snd"], "all": seen[:16],
                              "pids": sorted(pids)[:20]}
    except Exception:
        pass


def corner_set(j):
    """{"on", "site", "url", "spot" tl/tr/bl/br, "size" s/m/l, "sound", "big",
    "fav_add": {"name", "url" (left out = the page it is set to now)}, "fav_del": url}"""
    with CORNER_LOCK:
        reopen = False
        if "site" in j and j["site"] in CORNER_SITES:
            CORNER["site"], CORNER["url"] = j["site"], ""
            reopen = True
        if "url" in j:
            u = str(j["url"] or "").strip()
            if u and not u.startswith("https://"):
                raise ValueError("That link has to start with https://")
            CORNER["url"] = u[:500]
            reopen = True
        if isinstance(j.get("fav_add"), dict):
            name = re.sub(r"\s+", " ", str(j["fav_add"].get("name") or "")).strip()[:24]
            u = str(j["fav_add"].get("url") or "").strip()[:500] or corner_url()
            if not name:
                raise ValueError("Give the button a name first")
            if not u.startswith("https://"):
                raise ValueError("That link has to start with https://")
            CORNER["favs"] = [f for f in CORNER["favs"] if f.get("url") != u and f.get("name") != name][-23:] + [{"name": name, "url": u}]
        if j.get("fav_del"):
            CORNER["favs"] = [f for f in CORNER["favs"] if f.get("url") != j["fav_del"]]
        if "spot" in j and j["spot"] in ("tl", "tr", "bl", "br"):
            CORNER["spot"] = j["spot"]
        if "size" in j and j["size"] in CORNER_SIZES:
            CORNER["size"] = j["size"]
        if "sound" in j and bool(j["sound"]) != bool(CORNER["sound"]):
            CORNER["sound"] = bool(j["sound"])                 # (no reopen: muting used to reload the page and lose the game)
        if "big" in j:
            CORNER["big"] = bool(j["big"])
        was_on = bool(CORNER["on"])
        if "on" in j:
            CORNER["on"] = bool(j["on"])
            reopen = reopen or CORNER["on"]
            if not CORNER["on"]:
                CORNER["big"] = False
        corner_save()
        # The screen is read again when the game is TURNED ON: it was off and is now on (the On button, or a service
        # or link picked while it was off), or the On button is pressed while it is on. Not when the service or the
        # link is changed with the game already on (Andrew, Dec 31 9:14 am, asked which of the three should count:
        # "On button"). See CORNER_SCR.
        if CORNER["on"] and (not was_on or (j.get("on") and "site" not in j and "url" not in j)):
            CORNER_SCR[0] = None
    asked = ["%s=%s" % (k, j[k]) for k in ("on", "site", "spot", "size", "sound", "big") if k in j]
    if "url" in j:                                             # (where the link goes is enough: links can be long)
        asked.append("link=" + (urllib.parse.urlparse(str(j["url"] or "")).netloc or "none"))
    if asked:
        corner_note("asked from the app: " + ", ".join(asked))
    if os.name == "nt":
        # The window work (closing / opening Edge, asking Windows about processes) takes many seconds on Karaoke Go's
        # Atom, longer than the app waited: the window changed but the card never heard back (Andrew, Dec 16 1 am: "on
        # versus off nothing changes, the green doesn't change"). So it runs on its own and the answer comes at once.
        threading.Thread(target=corner_apply, args=(dict(j), reopen), daemon=True).start()
    return corner_view()


def corner_apply(j, reopen):
    with CORNER_LOCK:
        alive = CORNER_P is not None and CORNER_P.poll() is None
        if not CORNER["on"]:
            corner_kill()
            CORNER_WIN.clear()
            CORNER_SEEN.pop("cur", None)                       # (closed on purpose: not "closed by itself")
        elif (reopen and any(k in j for k in ("site", "url", "on"))) or not alive:
            if alive and "on" in j and not any(k in j for k in ("site", "url")):
                corner_place(activate=bool(j.get("big")))      # already open and nothing to load: just place it
            else:
                corner_open()
        else:
            corner_place(activate=bool(j.get("big")))
    if "sound" in j and CORNER["on"]:
        corner_sound()


def corner_loop():
    """Keeps the corner window where it belongs (every quarter second for the first 15 seconds after it opens, while
    Edge is still going full screen; every 2 seconds after), and opens it again if it was closed while it's switched
    on. Starts on its own when the PC does, if it was on."""
    last_open = 0
    while True:
        time.sleep(0.25 if time.time() - CORNER_OPENED[0] < 15 else 2)
        if os.name != "nt":
            time.sleep(5)
            continue
        try:
            with CORNER_LOCK:
                corner_watch()                              # (a history line when something changed since the last look;
                alive = CORNER_P is not None and CORNER_P.poll() is None   # first, so a window that died is seen before it is reopened)
                if CORNER["on"] and not alive and time.time() - last_open > 60:
                    last_open = time.time()
                    corner_open()
                elif CORNER["on"] and alive:
                    corner_place()
            if CORNER["on"] and time.time() - CORNER_SND.get("ran", 0) >= (6 if HOME else 2):
                CORNER_SND["ran"] = time.time()             # (every 6 s on a traveller: each look costs the Atom)
                corner_sound()                              # (outside the lock: slow on Karaoke Go, blocked taps)
            elif not CORNER["on"] and time.time() - CORNER_SND.get("stray_at", 0) > 30:
                CORNER_SND["stray_at"] = time.time()        # game off: a game window still open (its close was missed)
                stray = procs_psutil("corner-browser")      # is closed, so it can't keep playing (Karaoke Go, Dec 16)
                if stray:
                    log("game is off but its browser is still running (%d): closing it" % len(stray))
                    kill_profile("corner-browser")
            if not CORNER["on"] and time.time() - CORNER_SND.get("idle_at", 0) > 10:
                CORNER_SND["idle_at"] = time.time()         # game off: still make sure the TV page isn't left muted
                corner_sound()
        except Exception as e:
            log("corner_loop:", e)
            time.sleep(5)


def spotify_pids():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process Spotify -ErrorAction SilentlyContinue | ForEach-Object { $_.Id }"],
                       capture_output=True, text=True, timeout=20)
    return {int(x) for x in r.stdout.split() if x.strip().isdigit()}


def quiet_now():
    """Music off from the app ("🔇 No music"): the open mic's song ends at once and no new one starts until the ticker
    is on karaoke again. Before, the open mic only noticed the ticker had stopped asking after ~30 s and played on to
    the end of its song (Andrew, Dec 16 1:49 am: "the no music button ... had a huge delay before it finally stopped").
    A singer's song is left alone."""
    with LOCK:
        now = STATE["now"]
        out = {"ok": True, "singer_on": bool(now and not now.get("open_mic"))}
        if now and now.get("open_mic"):
            STATE["now"] = None
            STATE["player"].update(pos=0.0, paused=False, at=time.time(), id=None)
            STATE["seq"] += 1
            out["stopped"] = now.get("title")
        STATE["quiet_since"] = time.time()
        STATE["ticker_asked"] = 0
    log("music off from the app:", json.dumps(out))
    return out


def spotify_mute(mute):
    """The Spotify app's own sound on this PC off (karaoke) or on (jukebox on the PC). A backstop to the ticker pausing
    Spotify: once the karaoke came back and Spotify played on under it (Andrew, Dec 16 8:25 pm). Counts the sessions."""
    n = 0
    try:
        import comtypes
        comtypes.CoInitialize()
        for ses in sound_sessions():
            if ses.name == "spotify.exe":
                ses.SimpleAudioVolume.SetMute(1 if mute else 0, None)
                n += 1
    except Exception as e:
        log("spotify_mute:", e)
    return n


def jukebox_pc(on):
    """Jukebox on this PC (Spotify's own app plays): {"on": true} ends the open mic's song right away (a singer's
    song is left alone), stops the open mic starting another, and brings the Spotify app to the front (opening it if
    it isn't running). {"on": false}: the TV page comes back to the front. (Andrew, Dec 15: "Should jukebox pc close
    karaoke and show the Spotify app")"""
    out = {"ok": True}
    if on:
        with LOCK:
            now = STATE["now"]
            if now and now.get("open_mic"):
                STATE["now"] = None
                STATE["player"].update(pos=0.0, paused=False, at=time.time(), id=None)
                STATE["seq"] += 1
                out["stopped"] = now.get("title")
            STATE["quiet_since"] = time.time()
            STATE["ticker_asked"] = 0                              # the open mic waits until the ticker is on karaoke again
            out["singer_on"] = bool(STATE["now"])
    if os.name != "nt":
        return out
    out["spotify_muted"] = spotify_mute(not on)
    try:
        if on:
            pids = spotify_pids()
            if not pids:
                os.startfile("spotify:")                           # not running: open it (it comes up in front by itself)
                out["spotify"] = "opened"
            else:
                wins = [w for w in browser_windows() if w["pid"] in pids and w["area"] > 20000]
                if wins:
                    u = win_api()
                    hwnd = max(wins, key=lambda w: w["area"])["hwnd"]
                    if u.IsIconic(hwnd):
                        u.ShowWindow(hwnd, 9)                      # (it was minimised: restore)
                    u.ShowWindow(hwnd, 3)                          # full screen size
                    u.keybd_event(0x12, 0, 0, 0)
                    u.keybd_event(0x12, 0, 2, 0)
                    out["spotify"] = "front" if to_front(hwnd) else "behind"
                else:
                    os.startfile("spotify:")                       # running in the tray only: this brings its window up
                    out["spotify"] = "shown"
        else:
            # (v134 on the real PC: bringing the TV page forward was refused by Windows, so Spotify stayed on top.
            #  Now Spotify's window is minimised first; the TV page under it shows either way.)
            pids = spotify_pids()
            mins = 0
            for w in browser_windows():
                if w["pid"] in pids and w["area"] > 20000:
                    win_api().ShowWindow(w["hwnd"], 6)             # SW_MINIMIZE
                    mins += 1
            out["spotify_minimised"] = mins
            k = kiosk_window(browser_windows())
            out["tv_page_found"] = bool(k)
            if k:
                u = win_api()
                u.keybd_event(0x12, 0, 0, 0)                       # (a tap of Alt: Windows then lets this program
                u.keybd_event(0x12, 0, 2, 0)                       #  pick the front window)
                out["tv_page"] = to_front(k["hwnd"])
    except Exception as e:
        out["error"] = str(e)[:160]
    log("jukebox on the PC:", json.dumps(out))
    return out


def update_now():
    """Ask for this PC's update right away (what the Update Karaoke button does, from afar): leaves the "now" note the
    updater looks for, then tries to start the updater. Starting it needs rights the player may not have; then the
    updater still picks the note up at its own check, within 15 minutes."""
    out = {"ok": False}
    if os.name != "nt":
        return dict(out, error="Only on the Windows karaoke PC")
    try:
        with open(r"C:\ProgramData\karaoke\update-now.txt", "w") as f:
            f.write(time.strftime("%Y-%m-%dT%H:%M:%S"))
        out["ok"] = out["note"] = True
    except Exception as e:
        out["error"] = str(e)[:160]
    try:
        r = subprocess.run(["schtasks", "/Run", "/TN", "Karaoke PC sync"], capture_output=True, text=True, timeout=25)
        out["started"] = r.returncode == 0
        out["said"] = (r.stdout + r.stderr).strip()[:160]
    except Exception as e:
        out["started"] = False
        out["said"] = str(e)[:160]
    log("update asked for from afar:", json.dumps(out))
    return out


TVP = None


TV_FIX = {"at": 0.0, "count": 0, "last": ""}


def tv_crashed_fix():
    """The TV page's browser crashed ("This page is having a problem", STATUS_ACCESS_VIOLATION: Karaoke Go, Dec 16, both
    the TV page and the game window at once, "gotten us a couple times today"). The page stopped reporting, so: close
    every Edge of the TV page's profile, open it again, and open the game window again too if it is on (it went down with
    it). At most once every 2 minutes."""
    global TVP
    TV_FIX.update(at=time.time(), count=TV_FIX["count"] + 1, last=time.strftime("%H:%M:%S"))
    log("TV page stopped reporting: browser crashed? reopening it (and the game window if on)", json.dumps(mem_info()))
    try:
        kill_profile("tv-browser")
    except Exception as e:
        log("tv fix close:", e)
    TVP = None
    time.sleep(2)
    open_tv()
    if CORNER.get("on"):
        with CORNER_LOCK:
            corner_open()


def mem_info():
    """Memory left, and how much the browsers use (MB), for the crash notes and /api/info "mem"."""
    try:
        import psutil
        vm = psutil.virtual_memory()
        edge = 0
        for pr in psutil.process_iter(["name", "memory_info"]):
            try:
                if (pr.info["name"] or "").lower() in ("msedge.exe", "chrome.exe"):
                    edge += pr.info["memory_info"].rss
            except Exception:
                pass
        return {"total_mb": int(vm.total / 1e6), "free_mb": int(vm.available / 1e6), "used_pct": vm.percent,
                "browsers_mb": int(edge / 1e6)}
    except Exception as e:
        return {"err": str(e)[:80]}


def keep_tv():
    """The TV screen comes back by itself when a song is up and the screen was closed (checked every 20 seconds).
    Closing it to work on the PC is fine: it stays closed until someone adds a song. And a TV page that is open but
    has stopped reporting for 60 s has crashed: it is reopened (tv_crashed_fix)."""
    opened_at = time.time()
    while True:
        time.sleep(20)
        try:
            if os.name != "nt" or not CFG.get("open_tv"):
                continue
            busy = bool(STATE.get("now") or STATE.get("queue"))
            if busy and (TVP is None or TVP.poll() is not None):
                log("TV screen not open: opening it")
                open_tv()
                opened_at = time.time()
                continue
            heard = float(STATE["player"].get("at") or 0)
            if (TVP is not None and TVP.poll() is None and time.time() - max(heard, opened_at) > 60
                    and time.time() - TV_FIX["at"] > 120):
                tv_crashed_fix()
                opened_at = time.time()
        except Exception as e:
            log("keep_tv:", e)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass                                                  # a TV/phone hanging up mid-video is normal


def main():
    threading.Thread(target=watchdog, daemon=True).start()
    threading.Thread(target=sound_check_loop, daemon=True).start()
    threading.Thread(target=mend_loop, daemon=True).start()
    threading.Thread(target=prep_resume, daemon=True).start()
    threading.Thread(target=genre_loop, daemon=True).start()
    threading.Thread(target=word_finder_loop, daemon=True).start()
    threading.Thread(target=standin_loop, daemon=True).start()
    threading.Thread(target=trivia_watch, daemon=True).start()
    threading.Thread(target=corner_loop, daemon=True).start()
    threading.Thread(target=pointer_loop, daemon=True).start()
    threading.Thread(target=gfx_look, daemon=True).start()
    threading.Thread(target=line_keeper, daemon=True).start()
    threading.Thread(target=front_loop, daemon=True).start()
    srv = Server(("0.0.0.0", int(CFG["port"])), H)
    log(f"Bar Karaoke on port {CFG['port']} (songs: {CFG['songs']}, yt-dlp: {YTDLP})")
    threading.Thread(target=lambda: (time.sleep(2), open_tv()), daemon=True).start()
    threading.Thread(target=keep_tv, daemon=True).start()
    if HOME:                                                   # a travelling player: songs and words come from home
        log(f"this is a travelling player; home is {HOME}")
        threading.Thread(target=travel_loop, daemon=True).start()
        threading.Thread(target=travel_stock, daemon=True).start()
        threading.Thread(target=travel_words_server, daemon=True).start()
    else:
        threading.Thread(target=fill_twins, daemon=True).start()
    threading.Thread(target=lambda: [(scan_library(), purge_junk(), purge_doubles(), retired_clean(), time.sleep(600)) for _ in iter(int, 1)], daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
