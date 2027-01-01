import json, sys, difflib, re
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
va, vb = {k for k, v in a["ids"].items() if v}, {k for k, v in b["ids"].items() if v}
print("ids gone from the page:", sorted(set(a["ids"]) - set(b["ids"]))[:40]); print("ids new on the page:", sorted(set(b["ids"]) - set(a["ids"])))
print("on screen only BEFORE:", sorted(va - vb)); print("on screen only AFTER:", sorted(vb - va))
mv = [(k, a["box"][k], b["box"][k]) for k in sorted(va & vb) if a["box"][k] != b["box"][k]]
print("boxes that moved or changed size:", len(mv)); [print("   ", m) for m in mv[:12]]
vol = lambda s: re.sub(r"\d+:\d\d|\d+(\.\d+)? ?(GB|MB|%|s\b)", "~", s)
ta, tb = [vol(x) for x in a["text"].split("\n")], [vol(x) for x in b["text"].split("\n")]
d = [l for l in difflib.unified_diff(ta, tb, "a", "b", lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
print("text lines that differ:", len(d)); [print("   ", l[:200]) for l in d[:30]]
el = [l for l in difflib.unified_diff(a["all"], b["all"], "a", "b", lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
print("elements whose box or colours differ (of %d / %d):" % (len(a["all"]), len(b["all"])), len(el)); [print("   ", l[:170]) for l in el[:14]]
print("buttons differ:", [x for x in difflib.unified_diff(a["buttons"], b["buttons"], lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))][:10])
print("errors after:", b["errors"][:5], "| class before/after:", repr(a["cls"]), repr(b["cls"]))
