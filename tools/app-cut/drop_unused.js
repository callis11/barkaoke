// Remove declarations that nothing uses any more (names from the linter), and statements by their first characters.
//   node drop_unused.js page.html out.html name1,name2 [--prefix 'text']...
const acorn = require("acorn"), walk = require("acorn-walk"), fs = require("fs");
const [inp, out, names] = process.argv.slice(2);
const want = new Set(names.split(",").filter(Boolean));
const prefixes = process.argv.map((a, i) => a === "--prefix" ? process.argv[i + 1] : null).filter(Boolean);
let html = fs.readFileSync(inp, "utf8");
const blocks = [...html.matchAll(/<script>\n?([\s\S]*?)<\/script>/g)];
const b = blocks[blocks.length - 1]; let code = b[1];
const ast = acorn.parse(code, {ecmaVersion: 2022});
const cuts = [];
walk.full(ast, n => {
  if (n.type === "VariableDeclaration" && n.declarations.length === 1 && n.declarations[0].id.type === "Identifier" && want.has(n.declarations[0].id.name)) cuts.push(n);
  if (n.type === "FunctionDeclaration" && want.has(n.id.name)) cuts.push(n);
  if (n.type === "ExpressionStatement" && prefixes.some(p => code.slice(n.start, n.start + p.length) === p)) cuts.push(n);
});
cuts.sort((x, y) => y.start - x.start);
for (const s of cuts) {
  let a = s.start, e = s.end; const ls = code.lastIndexOf("\n", a - 1) + 1, le = code.indexOf("\n", e);
  const before = code.slice(ls, a), after = code.slice(e, le);
  console.log("  - " + code.slice(s.start, Math.min(s.end, s.start + 100)).replace(/\s+/g, " "));
  if (!before.trim() && (!after.trim() || /^\s*\/\/.*$/.test(after))) { a = ls; e = le + 1; } else if (/^ /.test(after)) e += 1;
  code = code.slice(0, a) + code.slice(e);
}
acorn.parse(code, {ecmaVersion: 2022});
html = html.slice(0, b.index) + "<script>\n" + code + "</script>" + html.slice(b.index + b[0].length);
fs.writeFileSync(out, html); console.log("removed", cuts.length);
