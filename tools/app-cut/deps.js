const acorn = require("acorn"), walk = require("acorn-walk"), fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
const code = scripts[1][1], base = html.slice(0, scripts[1].index).split("\n").length;
const ast = acorn.parse(code, {ecmaVersion: 2022, locations: true});
const decl = new Map();
ast.body.forEach(n => { const line = base + n.loc.start.line - 1, size = n.loc.end.line - n.loc.start.line + 1;
  if (n.type === "FunctionDeclaration") decl.set(n.id.name, [line, size, "fn"]);
  if (n.type === "VariableDeclaration") n.declarations.forEach(d => { if (d.id.type === "Identifier") decl.set(d.id.name, [line, size, n.kind]); }); });
for (const want of process.argv.slice(3).map(Number)) {
  const n = ast.body.find(x => base + x.loc.start.line - 1 === want); const refs = new Set();
  walk.full(n, x => { if (x.type === "Identifier" && decl.has(x.name)) refs.add(x.name); });
  if (n.type === "FunctionDeclaration") refs.delete(n.id.name);
  console.log(`line ${want}: uses ` + [...refs].map(r => `${r}@${decl.get(r)[0]}(+${decl.get(r)[1]},${decl.get(r)[2]})`).join(" "));
}
