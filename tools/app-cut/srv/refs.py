import ast, sys
src = open(sys.argv[1], encoding="utf-8").read(); tree = ast.parse(src)
targets = sys.argv[2].split(",")
core = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None
for n in tree.body:
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and (core is None or n.name in core):
        hits = {}
        for x in ast.walk(n):
            if isinstance(x, ast.Name) and x.id in targets: hits.setdefault(x.id, []).append(x.lineno)
        if hits: print(n.name + ":", " ".join("%s@%s" % (k, ",".join(map(str, sorted(set(v))[:14])) + ("…" if len(set(v)) > 14 else "")) for k, v in hits.items()))
# module-level statements (not defs)
hits = {}
for n in tree.body:
    if not isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        for x in ast.walk(n):
            if isinstance(x, ast.Name) and x.id in targets: hits.setdefault(x.id, []).append(x.lineno)
print("module level:", " ".join("%s@%s" % (k, ",".join(map(str, sorted(set(v))[:10]))) for k, v in hits.items()))
