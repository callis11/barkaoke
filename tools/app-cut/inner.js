// Statements inside the karaoke part (one big arrow function): which touch only ids the new page doesn't have?
const acorn = require("acorn"), walk = require("acorn-walk"), fs = require("fs");
const code = fs.readFileSync(process.argv[2], "utf8"), page = fs.readFileSync(process.argv[3], "utf8");
const goneIds = new Set(process.argv[4].split(","));
const ast = acorn.parse(code, {ecmaVersion: 2022, locations: true});
const iife = ast.body.filter(n => n.type === "ExpressionStatement" && n.expression.type === "CallExpression" && n.expression.callee.body).sort((a, b) => (b.end - b.start) - (a.end - a.start))[0];
const body = iife.expression.callee.body.body;
const idsOf = n => { const ids = new Set(), all = new Set(); walk.full(n, x => { const lit = x.type === "Literal" && typeof x.value === "string" ? x.value : x.type === "TemplateElement" ? x.value.raw : null;
  if (lit) for (const m of lit.matchAll(/#([A-Za-z][\w-]*)/g)) { all.add(m[1]); if (goneIds.has(m[1])) ids.add(m[1]); } }); return [ids, all]; };
const declared = n => { const d = new Set(); if (n.type === "FunctionDeclaration") d.add(n.id.name); if (n.type === "VariableDeclaration") n.declarations.forEach(x => x.id.type === "Identifier" && d.add(x.id.name)); return d; };
const rows = body.map(n => { const [g, all] = idsOf(n); return {n, g, all, d: declared(n), line: n.loc.start.line, size: n.loc.end.line - n.loc.start.line + 1, head: code.slice(n.start, Math.min(n.end, n.start + 64)).replace(/\s+/g, " ")}; });
const only = rows.filter(r => r.g.size && [...r.all].every(x => goneIds.has(x) || !page.includes(`id="${x}"`)));
const mixed = rows.filter(r => r.g.size && !only.includes(r));
console.log(`inner statements: ${rows.length}; touch ONLY gone ids: ${only.length} (${only.reduce((t, r) => t + r.size, 0)} lines); mixed: ${mixed.length}`);
console.log("ONLY:\n" + only.map(r => `${r.line}(+${r.size})${r.d.size ? " DECL " + [...r.d] : ""} ${r.head.slice(0, 50)}`).join("\n"));
console.log("MIXED:\n" + mixed.map(r => `${r.line}(+${r.size})${r.d.size ? " DECL " + [...r.d] : ""} gone:${[...r.g].join(",")} :: ${r.head.slice(0, 40)}`).join("\n"));
fs.writeFileSync("/tmp/cut/inner-only.json", JSON.stringify(only.map(r => [r.line, r.n.loc.end.line, [...r.d]])));
