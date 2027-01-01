"""Helpers for cutting a Python program down: remove if/elif branches by their test, and prune what nothing uses."""
import ast, re

def find_func(tree, *names):
    node = tree
    for nm in names:
        node = next(n for n in ast.walk(node) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == nm and n is not node)
    return node

def chain_nodes(first):
    out, node = [], first
    while True:
        out.append(node)
        if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If) and node.orelse[0].col_offset == node.col_offset:
            node = node.orelse[0]
        else:
            return out, node.orelse

def drop_branches(src, container_path, want, in_try=False, in_branch=None):
    """Remove the if/elif branches (and stand-alone ifs) directly inside a function whose test source matches `want`."""
    tree = ast.parse(src); L = src.split("\n")
    fn = find_func(tree, *container_path)
    body = fn.body
    if in_try:
        body = next(s for s in body if isinstance(s, ast.Try)).body
    if in_branch:
        for st in body:
            if isinstance(st, ast.If):
                nodes, _ = chain_nodes(st)
                hit = [n for n in nodes if in_branch in ast.get_source_segment(src, n.test)]
                if hit:
                    body = hit[0].body; break
    kill, promote, n = set(), [], 0
    for st in body:
        if not isinstance(st, ast.If):
            continue
        nodes, tail = chain_nodes(st)
        kept_any = False
        for i, node in enumerate(nodes):
            test = ast.get_source_segment(src, node.test)
            if want(test):
                n += 1
                end = node.body[-1].end_lineno
                for ln in range(node.lineno, end + 1):
                    kill.add(ln)
            else:
                if not kept_any and i > 0:
                    promote.append(node.lineno)              # the first branch left must start with "if"
                kept_any = True
        if not kept_any and tail:
            raise ValueError("every branch of a chain with an else would go")
    for ln in promote:
        L[ln - 1] = re.sub(r"^(\s*)elif\b", r"\1if", L[ln - 1], 1)
    out = "\n".join(l for i, l in enumerate(L, 1) if i not in kill)
    ast.parse(out)
    return out, n

def prune(src, keep=(), rounds=40, verbose=False):
    """Remove top-level functions / classes / simple assignments and class methods that nothing refers to by name."""
    removed = []
    for _ in range(rounds):
        tree = ast.parse(src); L = src.split("\n")
        used = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.Name): used[n.id] = used.get(n.id, 0) + 1
            elif isinstance(n, ast.Attribute): used[n.attr] = used.get(n.attr, 0) + 1
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.isidentifier(): used[n.value] = used.get(n.value, 0) + 1
        kill = []
        def self_refs(node, name):
            return sum(1 for x in ast.walk(node) if (isinstance(x, ast.Name) and x.id == name) or (isinstance(x, ast.Attribute) and x.attr == name))
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name not in keep:
                if used.get(n.name, 0) - self_refs(n, n.name) <= 0:
                    kill.append((n, n.name)); continue
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id not in keep:
                nm = n.targets[0].id
                if used.get(nm, 0) - 1 <= 0:                                  # only its own assignment mentions it
                    kill.append((n, nm)); continue
            if isinstance(n, ast.ClassDef):
                for m in n.body:
                    if isinstance(m, ast.FunctionDef) and not m.name.startswith("__") and m.name not in keep and not m.decorator_list:
                        if used.get(m.name, 0) - self_refs(m, m.name) <= 0:
                            kill.append((m, n.name + "." + m.name))
        if not kill:
            break
        dead = set()
        for node, name in kill:
            start = node.lineno
            while start - 2 >= 0 and L[start - 2].lstrip().startswith("#") and (len(L[start - 2]) - len(L[start - 2].lstrip())) == node.col_offset:
                start -= 1                                                   # its own comment lines go with it
            for ln in range(start, node.end_lineno + 1): dead.add(ln)
            removed.append((name, node.end_lineno - node.lineno + 1))
        src = "\n".join(l for i, l in enumerate(L, 1) if i not in dead)
        try:
            ast.parse(src)
        except SyntaxError as e:
            raise SystemExit("prune broke the file near line %s: %s" % (e.lineno, e.msg))
    return src, removed


def set_def(src, path, new=None):
    """Replace (or with new=None remove) a function, a class, or Class.method, by name."""
    tree = ast.parse(src); L = src.split("\n")
    parts = path.split(".")
    node = next(n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == parts[0])
    if len(parts) == 2:
        node = next(n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == parts[1])
    start = node.lineno - len(getattr(node, "decorator_list", []))
    body = [] if new is None else new.rstrip("\n").split("\n")
    out = L[:start - 1] + body + L[node.end_lineno:]
    if new is None:                                   # no double blank lines left behind
        i = start - 1
        while 0 < i < len(out) and out[i].strip() == "" and out[i - 1].strip() == "":
            del out[i]
    res = "\n".join(out)
    ast.parse(res)
    return res


def get_def(src, path):
    tree = ast.parse(src); L = src.split("\n")
    parts = path.split(".")
    node = next(n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == parts[0])
    if len(parts) == 2:
        node = next(n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == parts[1])
    return "\n".join(L[node.lineno - 1:node.end_lineno])


def reach_prune(src, keep=()):
    """Keep only the top-level things the program's start (the __main__ block) reaches by name; drop the rest, also
    groups of things that only use each other."""
    tree = ast.parse(src); L = src.split("\n")
    def defined(st):
        out = set()
        if isinstance(st, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            out.add(st.name); return out
        if isinstance(st, (ast.Import, ast.ImportFrom)):
            for a in st.names: out.add((a.asname or a.name).split(".")[0])
            return out
        nodes = [st] if isinstance(st, (ast.Assign, ast.AnnAssign, ast.AugAssign)) else [n for n in ast.walk(st) if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Import, ast.ImportFrom, ast.FunctionDef))]
        for n in nodes:
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                for a in n.names: out.add((a.asname or a.name).split(".")[0])
            elif isinstance(n, ast.FunctionDef): out.add(n.name)
            else:
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    for x in ast.walk(t):
                        if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store): out.add(x.id)
        return out
    items = [(st, defined(st)) for st in tree.body]
    owner = {}
    for i, (st, d) in enumerate(items):
        for nm in d: owner.setdefault(nm, []).append(i)
    def names(st):
        return {x.id for x in ast.walk(st) if isinstance(x, ast.Name)}
    is_main = lambda st: isinstance(st, ast.If) and isinstance(st.test, ast.Compare) and getattr(st.test.left, "id", "") == "__name__"
    reach, todo = set(), [i for i, (st, d) in enumerate(items) if is_main(st) or (d & set(keep)) or isinstance(st, (ast.Import, ast.ImportFrom)) or (isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant))]
    while todo:
        i = todo.pop()
        if i in reach: continue
        reach.add(i)
        for nm in names(items[i][0]):
            for j in owner.get(nm, []):
                if j not in reach: todo.append(j)
    # module-level statements that define nothing (set-up calls): kept only if everything they use is kept
    changed = True
    while changed:
        changed = False
        for i, (st, d) in enumerate(items):
            if i in reach or d: continue
            used = [nm for nm in names(st) if nm in owner]
            if all(any(j in reach for j in owner[nm]) for nm in used):
                reach.add(i); changed = True
    dead, removed = set(), []
    for i, (st, d) in enumerate(items):
        if i in reach: continue
        start = st.lineno - len(getattr(st, "decorator_list", []))
        while start - 2 >= 0 and L[start - 2].startswith("#"):
            start -= 1
        for ln in range(start, st.end_lineno + 1): dead.add(ln)
        removed.append((",".join(sorted(d)) or L[st.lineno - 1].strip()[:40], st.end_lineno - st.lineno + 1))
    out = "\n".join(l for i, l in enumerate(L, 1) if i not in dead)
    out = re.sub(r"\n{4,}", "\n\n\n", out)
    ast.parse(out)
    return out, removed
