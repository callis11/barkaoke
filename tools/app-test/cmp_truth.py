import json, sys, difflib
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
va, vb = {k for k, v in a["ids"].items() if v}, {k for k, v in b["ids"].items() if v}
print("on screen only in OLD:", sorted(va - vb)); print("on screen only in NEW:", sorted(vb - va))
ta, tb = a["text"].split("\n"), b["text"].split("\n")
d = [l for l in difflib.unified_diff(ta, tb, "old", "new", lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
print("text lines that differ:", len(d)); [print("  ", l[:230]) for l in d[:40]]
print("buttons/links/fields on screen: old %d, new %d; differ: %s" % (len(a["buttons"]), len(b["buttons"]), [x for x in difflib.unified_diff(a["buttons"], b["buttons"], lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))][:20]))
print("requests old:", a["requests"]); print("requests new:", b["requests"]); print("errors new:", b["errors"][:6])
