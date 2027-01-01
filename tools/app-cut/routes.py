import ast, sys
src = open(sys.argv[1], encoding="utf-8").read(); L = src.split("\n")
tree = ast.parse(src)
mh = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "make_handler")
cls = next(n for n in ast.walk(mh) if isinstance(n, ast.ClassDef))
for fn in cls.body:
    if isinstance(fn, ast.FunctionDef):
        print("## %s %d-%d (%d lines)" % (fn.name, fn.lineno, fn.end_lineno, fn.end_lineno - fn.lineno + 1))
        if fn.name in ("do_GET", "do_POST"):
            for st in fn.body:
                if isinstance(st, ast.If):
                    node, first = st, True
                    while True:
                        test = ast.get_source_segment(src, node.test).replace("\n", " ")[:70]
                        body_end = node.body[-1].end_lineno
                        print("   %s %d-%d (%d) %s" % ("if  " if first else "elif", node.lineno, body_end, body_end - node.lineno + 1, test))
                        first = False
                        if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If) and node.orelse[0].col_offset == node.col_offset: node = node.orelse[0]
                        elif len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If): node = node.orelse[0]
                        else:
                            if node.orelse: print("   else %d-%d" % (node.orelse[0].lineno, node.orelse[-1].end_lineno))
                            break
                else:
                    print("   stmt %d-%d %s" % (st.lineno, st.end_lineno, L[st.lineno - 1].strip()[:70]))
