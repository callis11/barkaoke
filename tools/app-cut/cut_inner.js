// Drop, at any depth, the statements that only touch page elements the karaoke PC's page no longer has.
//   node cut_inner.js in.js out.js id1,id2,...
const acorn = require("acorn"), walk = require("acorn-walk"), fs = require("fs");
const [inp, out, list] = process.argv.slice(2);
const gone = new Set(list.split(","));
let code = fs.readFileSync(inp, "utf8");
const ast = acorn.parse(code, {ecmaVersion: 2022, locations: true});
const ids = n => { const g = new Set(), other = new Set(); walk.full(n, x => {
  const lit = x.type === "Literal" && typeof x.value === "string" ? x.value : x.type === "TemplateElement" ? x.value.raw : null;
  if (lit) for (const m of lit.matchAll(/#([A-Za-z][\w-]*)/g)) (gone.has(m[1]) ? g : other).add(m[1]); });
  return [g, other]; };
const hasDecl = n => { let d = false; walk.simple(n, {FunctionDeclaration() { d = true; }}); return d || n.type === "VariableDeclaration" || n.type === "FunctionDeclaration"; };
const cuts = [];
const visit = (n, parent) => {
  if (!n || typeof n.type !== "string") return;
  const stmtList = n.type === "BlockStatement" || n.type === "Program" ? n.body : null;
  if (stmtList) {
    for (const s of stmtList) {
      const [g, other] = ids(s);
      // "#abc" strings that are colours or other text never name a page element we kept: only real ids count as "other"
      const realOther = [...other].filter(x => PAGE_IDS.has(x));
      if (g.size && !realOther.length && (s.type === "ExpressionStatement" || s.type === "IfStatement") && !hasDecl(s)) { cuts.push(s); continue; }
      visit(s, n);
    }
    return;
  }
  for (const k of Object.keys(n)) { const v = n[k]; if (Array.isArray(v)) v.forEach(c => c && typeof c.type === "string" && visit(c, n)); else if (v && typeof v.type === "string") visit(v, n); }
};
const PAGE_IDS = new Set(fs.readFileSync(process.argv[5], "utf8").match(/\bid="([^"]+)"/g).map(s => s.slice(4, -1)));
visit(ast, null);
cuts.sort((a, b) => b.start - a.start);
let lines = 0;
for (const s of cuts) {
  // take the whole line(s) when the statement is alone on them; else just the statement (and one following space)
  let a = s.start, b = s.end;
  const ls = code.lastIndexOf("\n", a - 1) + 1, le = code.indexOf("\n", b);
  const before = code.slice(ls, a), after = code.slice(b, le < 0 ? code.length : le);
  if (!before.trim() && (!after.trim() || /^\s*\/\/.*$/.test(after))) { a = ls; b = le < 0 ? code.length : le + 1; }
  else if (/^ /.test(after)) b += 1;
  lines += code.slice(a, b).split("\n").length - 1;
  code = code.slice(0, a) + code.slice(b);
}
fs.writeFileSync(out, code);
console.log(`dropped ${cuts.length} statements (${lines} whole lines)`);
try { acorn.parse(code, {ecmaVersion: 2022}); console.log("still parses"); } catch (e) { console.log("PARSE ERROR", e.message); }
