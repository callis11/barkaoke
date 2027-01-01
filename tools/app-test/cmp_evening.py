import json, sys
A, B = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
VOL = {"pos", "ready_in", "starts_in", "words_in", "progress", "id", "pid", "t", "left", "ends", "at", "ver", "mem", "mem_free", "age", "seen_ago", "uptime", "ticks", "since", "now_ms", "free_gb", "ts", "ip", "ips", "secs_left", "deadline", "t0", "asked_at", "code"}
def scrub(x, path=""):
    if isinstance(x, dict):
        return {k: ("~" if k in VOL and not isinstance(v, (dict, list)) else scrub(v, path + "." + k)) for k, v in x.items()}
    if isinstance(x, list): return [scrub(v, path) for v in x]
    return x
def view(v):                                  # the parts of the karaoke view the PC's page reads
    if not isinstance(v, dict) or "pikaraoke" not in v: return v
    pk, sp = v.get("pikaraoke") or {}, v.get("spotify") or {}
    out = {"on": bool(v.get("on")), "sp": {k: sp.get(k) for k in ("mode", "music_on", "juke_on")}, "follow": bool(sp.get("follow")),
           "pk": {k: pk.get(k) for k in ("next_up", "note", "now", "queue", "up", "url", "on", "err")}, "words": bool(pk.get("words")), "driving": bool(pk.get("driving"))}
    for k in v:
        if k not in ("pikaraoke", "spotify", "on", "title", "artist", "secs", "started", "paused", "pos", "sp_pos", "line", "lines", "next_line", "offset", "mismatch", "start_delay", "holding", "mic", "engine", "ver", "standin"): out["+" + k] = v[k]
    return out
def diff(a, b, path=""):
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a: out.append("%s.%s only NEW: %s" % (path, k, json.dumps(b[k], ensure_ascii=False)[:70]))
            elif k not in b: out.append("%s.%s only OLD: %s" % (path, k, json.dumps(a[k], ensure_ascii=False)[:70]))
            else: out += diff(a[k], b[k], path + "." + k)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): out += diff(x, y, "%s[%d]" % (path, i))
    elif a != b:
        out.append("%s: OLD %s | NEW %s" % (path, json.dumps(a, ensure_ascii=False)[:90], json.dumps(b, ensure_ascii=False)[:90]))
    return out
same = 0
for i, (x, y) in enumerate(zip(A, B)):
    d = []
    if x.get("code") != y.get("code"): d.append("code: OLD %s | NEW %s" % (x.get("code"), y.get("code")))
    d += diff(scrub(view(x.get("got"))), scrub(view(y.get("got"))))
    if d:
        print("%2d %s" % (i, x["what"])); [print("     " + l[:230]) for l in d[:6]]
        if len(d) > 6: print("     ... %d more" % (len(d) - 6))
    else: same += 1
print("steps: %d, the same: %d" % (len(A), same))
