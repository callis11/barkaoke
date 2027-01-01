// Fold what is always true or always false out of a page's script.   node fold.js IN.html OUT.html RULES.json
//
// RULES.json: {"false": ["exact source text", ...], "true": [...], "falseRe": ["regex", ...], "trueRe": [...]}
// An expression whose source text (spaces squeezed) is in "false"/"true", or matches a falseRe/trueRe, is that
// constant. From there it simplifies, again and again until nothing changes:
//     !true -> false            true && x -> x          x || false -> x         c ? a : b -> a or b
//     if (false) {...} -> gone (its else stays)          if (true) {...} -> the block's statements
//     const SI = false;  ->  gone, and SI becomes false wherever it is used (only a const, only when every
//                            declaration of that name in the script folds to the same constant)
//     a statement left as just "false;" -> gone
// Nothing else is touched: the text of what stays is kept exactly (this splices the source, it doesn't reprint it).
const fs = require("fs"), acorn = require("acorn"), walk = require("acorn-walk");
const [inp, out, rulesFile] = process.argv.slice(2);
const R = JSON.parse(fs.readFileSync(rulesFile, "utf8"));
const FALSE = new Set((R.false || []).map(sq)), TRUE = new Set((R.true || []).map(sq));
const FRE = (R.falseRe || []).map(x => new RegExp(x)), TRE = (R.trueRe || []).map(x => new RegExp(x));
function sq(s) { return s.replace(/\s+/g, " ").trim(); }
let stats = {patterns: 0, exprs: 0, ifs: 0, consts: 0, stmts: 0};

const isBool = n => n && n.type === "Literal" && typeof n.value === "boolean";
const unp = n => { while (n && n.type === "ParenthesizedExpression") n = n.expression; return n; };
function pure(n) {
  n = unp(n);
  if (!n) return false;
  if (n.type === "Identifier" || n.type === "Literal" || n.type === "ThisExpression") return true;
  if (n.type === "MemberExpression") return pure(n.object) && (!n.computed || pure(n.property));
  if (n.type === "UnaryExpression" && n.operator === "!") return pure(n.argument);
  if (n.type === "LogicalExpression" || n.type === "BinaryExpression") return pure(n.left) && pure(n.right);
  return false;
}
const SIMPLE = new Set(["Identifier", "Literal", "MemberExpression", "CallExpression", "TemplateLiteral", "ArrayExpression", "ThisExpression", "ParenthesizedExpression", "NewExpression"]);
function needsParens(child, parent, role) {
  if (!parent) return false;
  if (parent.type === "ArrowFunctionExpression" && role === "body") return child.type === "ObjectExpression" || child.type === "SequenceExpression";
  if (SIMPLE.has(child.type)) return false;
  if (["LogicalExpression", "BinaryExpression", "UnaryExpression", "AwaitExpression", "SpreadElement"].includes(parent.type)) return true;
  if (parent.type === "MemberExpression" && role === "object") return true;
  if (parent.type === "CallExpression" && role === "callee") return true;
  if (parent.type === "ConditionalExpression") return role === "test" || child.type === "SequenceExpression" || child.type === "AssignmentExpression" || child.type === "ArrowFunctionExpression" && role === "test";
  return false;
}

function foldOnce(code) {
  const ast = acorn.parse(code, {ecmaVersion: 2022, preserveParens: true});
  const parents = new Map(), roles = new Map();
  walk.fullAncestor(ast, (node, anc) => {
    const p = anc[anc.length - 2];
    if (p) { parents.set(node, p); for (const k of Object.keys(p)) { const v = p[k]; if (v === node || (Array.isArray(v) && v.includes(node))) roles.set(node, k); } }
  });
  const src = n => code.slice(n.start, n.end);
  const edits = [];                                       // [start, end, text]
  const put = (n, text, child) => {
    const p = parents.get(n), role = roles.get(n);
    if (child && needsParens(child, p, role)) text = "(" + text + ")";
    edits.push([n.start, n.end, text]);
  };
  // which const names are a plain true/false everywhere they are declared
  const decl = {};
  walk.full(ast, n => {
    if (n.type === "VariableDeclaration") for (const d of n.declarations) if (d.id.type === "Identifier") {
      const v = n.kind === "const" && isBool(unp(d.init)) ? String(unp(d.init).value) : "other";
      (decl[d.id.name] = decl[d.id.name] || new Set()).add(v);
    }
    if (n.type === "FunctionDeclaration" && n.id) (decl[n.id.name] = decl[n.id.name] || new Set()).add("other");
    if (/Function/.test(n.type)) for (const p of n.params) walk.full(p, x => { if (x.type === "Identifier") (decl[x.name] = decl[x.name] || new Set()).add("other"); });
    if (n.type === "CatchClause" && n.param && n.param.type === "Identifier") (decl[n.param.name] = decl[n.param.name] || new Set()).add("other");
  });
  if (!foldOnce.already) foldOnce.already = new Set(Object.keys(decl).filter(k => !(decl[k].size === 1 && decl[k].has("other"))));   // (first pass of a script)
  const konst = {};
  for (const k of Object.keys(decl)) if (decl[k].size === 1 && !decl[k].has("other") && !foldOnce.already.has(k)) konst[k] = [...decl[k]][0];
  // line-aware removal of a whole statement
  const lineOf = n => { let a = n.start, b = n.end; const ls = code.lastIndexOf("\n", a - 1) + 1; const le = code.indexOf("\n", b);
    const before = code.slice(ls, a), after = code.slice(b, le < 0 ? code.length : le);
    if (/^\s*$/.test(before) && /^\s*(\/\/.*)?$/.test(after)) return [ls, (le < 0 ? code.length : le + 1)];
    return [a, b]; };
  const dedent = (text, by) => text.split("\n").map(l => l.startsWith(" ".repeat(by)) ? l.slice(by) : l).join("\n");
  const blockBody = (blk, ifNode) => {                 // the statements of a block, as text, one level less deep
    if (blk.type !== "BlockStatement") return null;
    const hasDecl = blk.body.some(s => (s.type === "VariableDeclaration" && s.kind !== "var") || s.type === "ClassDeclaration" || s.type === "FunctionDeclaration");
    const p = parents.get(ifNode);
    if (hasDecl || !p || (p.type !== "BlockStatement" && p.type !== "Program")) return null;
    if (!blk.body.length) return "";
    const ls = code.lastIndexOf("\n", ifNode.start - 1) + 1;
    if (!/^\s*$/.test(code.slice(ls, ifNode.start))) return null;             // the if doesn't start its line: keep the braces
    const first = code.indexOf("\n", blk.start);
    if (first < 0 || first > blk.body[0].start) return null;                  // statements on the "{" line: keep the braces
    const lastNl = code.lastIndexOf("\n", blk.end - 1);
    if (!/^\s*\}$/.test(code.slice(lastNl + 1, blk.end))) return null;
    return dedent(code.slice(first + 1, lastNl), 2);
  };
  let done = false;
  const touched = n => edits.some(e => !(n.end <= e[0] || n.start >= e[1]));
  walk.full(ast, n => {
    if (touched(n)) return;
    const p = parents.get(n), role = roles.get(n);
    // 1. the given expressions
    if (/Expression$/.test(n.type) && n.type !== "ParenthesizedExpression" && !isBool(n)) {
      const t = sq(src(n));
      const val = FALSE.has(t) || FRE.some(r => r.test(t)) ? "false" : TRUE.has(t) || TRE.some(r => r.test(t)) ? "true" : null;
      if (val) { stats.patterns++; return put(n, val); }
    }
    // const names
    if (n.type === "Identifier" && konst[n.name] && p) {
      const isRef = !((p.type === "MemberExpression" && role === "property" && !p.computed) || (p.type === "Property" && role === "key" && !p.computed && !p.shorthand) ||
                      (p.type === "VariableDeclarator" && role === "id") || p.type === "LabeledStatement" || p.type === "BreakStatement" || p.type === "ContinueStatement" || (p.type === "MethodDefinition" && role === "key"));
      if (isRef && !(p.type === "Property" && p.shorthand)) { stats.consts++; return put(n, konst[n.name]); }
    }
    if (n.type === "VariableDeclaration" && n.kind === "const" && n.declarations.length === 1 && n.declarations[0].id.type === "Identifier" && konst[n.declarations[0].id.name] && p && (p.type === "BlockStatement" || p.type === "Program")) {
      const [a, b] = lineOf(n); stats.stmts++; return edits.push([a, b, ""]);
    }
    if (n.type === "ParenthesizedExpression" && isBool(n.expression)) return put(n, String(n.expression.value));
    if (n.type === "UnaryExpression" && n.operator === "!" && isBool(unp(n.argument))) { stats.exprs++; return put(n, String(!unp(n.argument).value)); }
    if (n.type === "LogicalExpression" && (n.operator === "||" || n.operator === "&&")) {
      const L = unp(n.left), Rt = unp(n.right), or = n.operator === "||";
      if (isBool(L)) { stats.exprs++; return L.value === or ? put(n, String(or)) : put(n, src(n.right), n.right); }
      if (isBool(Rt)) { if (Rt.value !== or) { stats.exprs++; return put(n, src(n.left), n.left); } if (pure(n.left)) { stats.exprs++; return put(n, String(or)); } }
    }
    if (n.type === "ConditionalExpression" && isBool(unp(n.test))) { stats.exprs++; const c = unp(n.test).value ? n.consequent : n.alternate; return put(n, src(c), c); }
    if (n.type === "IfStatement" && isBool(unp(n.test))) {
      stats.ifs++;
      const keep = unp(n.test).value ? n.consequent : n.alternate;
      const isElse = p && p.type === "IfStatement" && role === "alternate";
      if (!keep) {
        if (isElse) return edits.push([p.consequent.end, n.end, ""]);          // "else if (false) {...}" with nothing after: the else goes too
        if (p && (p.type === "BlockStatement" || p.type === "Program")) { const [a, b] = lineOf(n); return edits.push([a, b, ""]); }
        return edits.push([n.start, n.end, ";"]);
      }
      if (isElse) return edits.push([n.start, n.end, src(keep)]);              // "else if (true) X" -> "else X";  "else if (false) A else B" -> "else B"
      const body = blockBody(keep, n);
      if (body !== null) { const ls = code.lastIndexOf("\n", n.start - 1) + 1; const le = code.indexOf("\n", n.end); return edits.push([ls, le < 0 ? code.length : le + 1, body ? body + "\n" : ""]); }
      return edits.push([n.start, n.end, src(keep)]);
    }
    if (n.type === "ExpressionStatement" && isBool(unp(n.expression)) && !n.directive && p && (p.type === "BlockStatement" || p.type === "Program")) {
      const [a, b] = lineOf(n); stats.stmts++; return edits.push([a, b, ""]);
    }
  });
  if (!edits.length) return null;
  edits.sort((a, b) => b[0] - a[0]);
  let res = code, lastStart = Infinity;
  for (const [a, b, t] of edits) { if (b > lastStart) continue; res = res.slice(0, a) + t + res.slice(b); lastStart = a; }
  return res;
}

let nScripts = 0;
const html = fs.readFileSync(inp, "utf8");
const result = html.replace(/(<script>)([\s\S]*?)(<\/script>)/g, (m, a, code, z) => {
  nScripts++;
  foldOnce.already = null;
  for (let i = 0; i < 60; i++) { const next = foldOnce(code); if (next === null) break; acorn.parse(next, {ecmaVersion: 2022}); code = next; }
  return a + code + z;
});
fs.writeFileSync(out, result);
console.log(`folded in ${nScripts} script(s): ${stats.patterns} given expressions, ${stats.exprs} simplified, ${stats.ifs} ifs, ${stats.consts} uses of constant names, ${stats.stmts} statements dropped; ${html.split("\n").length} -> ${result.split("\n").length} lines`);
