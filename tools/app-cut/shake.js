// Tree-shake the phone page's main script at top-level-statement granularity, DOM-aware.
//   node shake.js index.html keep-ids.json [--emit out.js] [--force a,b] [--drop a,b]
const acorn = require("acorn"), walk = require("acorn-walk"), fs = require("fs");
const args = process.argv.slice(2);
const html = fs.readFileSync(args[0], "utf8");
const opt = n => { const i = args.indexOf(n); return i < 0 ? null : args[i + 1]; };
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
const which = +(opt("--script") || 2) - 1;
const code = scripts[which][1], base = html.slice(0, scripts[which].index).split("\n").length;
const bodyHtml = html.slice(html.indexOf("<body"), scripts[0].index);
const keepHtml = fs.existsSync(args[1]) ? fs.readFileSync(args[1], "utf8") : "";
const idsIn = h => new Set([...h.matchAll(/\bid="([^"]+)"/g)].map(m => m[1]));
const allIds = idsIn(bodyHtml), keptIds = idsIn(keepHtml);
const ast = acorn.parse(code, {ecmaVersion: 2022, locations: true});
const S = ast.body.map((n, i) => {
  const declared = new Set(), refs = new Set(), ids = new Set();
  if (n.type === "FunctionDeclaration") declared.add(n.id.name);
  if (n.type === "VariableDeclaration") n.declarations.forEach(d => { const pat = p => { if (!p) return; if (p.type === "Identifier") declared.add(p.name); else if (p.type === "ObjectPattern") p.properties.forEach(q => pat(q.value || q.argument)); else if (p.type === "ArrayPattern") p.elements.forEach(pat); else if (p.type === "AssignmentPattern") pat(p.left); else if (p.type === "RestElement") pat(p.argument); }; pat(d.id); });
  if (n.type === "ClassDeclaration") declared.add(n.id.name);
  walk.full(n, x => {
    if (x.type === "Identifier") refs.add(x.name);
    const lit = x.type === "Literal" && typeof x.value === "string" ? x.value : x.type === "TemplateElement" ? x.value.raw : null;
    if (lit) { for (const m of lit.matchAll(/#([A-Za-z][\w-]*)/g)) if (allIds.has(m[1])) ids.add(m[1]); }
  });
  // getElementById("x")
  walk.simple(n, {CallExpression(c) { if (c.callee.type === "MemberExpression" && c.callee.property.name === "getElementById" && c.arguments[0] && c.arguments[0].type === "Literal" && allIds.has(c.arguments[0].value)) ids.add(c.arguments[0].value); }});
  return {i, n, line: base + n.loc.start.line - 1, size: n.loc.end.line - n.loc.start.line + 1, declared, refs, ids,
          text: code.slice(n.start, n.end), head: code.slice(n.start, Math.min(n.end, n.start + 70)).replace(/\s+/g, " ")};
});
const declOf = new Map(); S.forEach(s => s.declared.forEach(d => declOf.set(d, s.i)));
const force = new Set((opt("--force") || "").split(",").filter(Boolean).map(Number)), drop = new Set((opt("--drop") || "").split(",").filter(Boolean).map(Number));
const keep = new Set();
const isDecl = s => s.declared.size > 0;
S.forEach(s => { if (drop.has(s.line)) return; const k = [...s.ids].filter(x => keptIds.has(x)).length, r = [...s.ids].filter(x => !keptIds.has(x)).length;
  s.k = k; s.r = r;
  if (force.has(s.line) || (!isDecl(s) && k > 0 && r === 0)) keep.add(s.i); });
let grew = true;
while (grew) { grew = false; for (const i of [...keep]) for (const r of S[i].refs) { const d = declOf.get(r); if (d !== undefined && !keep.has(d) && !drop.has(S[d].line)) { keep.add(d); grew = true; } } }
const lines = a => a.reduce((t, s) => t + s.size, 0);
const kept = S.filter(s => keep.has(s.i)), gone = S.filter(s => !keep.has(s.i));
console.log(`statements ${S.length} (${lines(S)} lines): keep ${kept.length} (${lines(kept)} lines), drop ${gone.length} (${lines(gone)} lines)`);
const show = (t, a) => { console.log(`-- ${t} (${a.length})`); console.log(a.map(s => `${s.line}(+${s.size})[k${s.k} r${s.r}] ${s.head.slice(0, 58)}`).join("\n")); };
if (args.includes("--report")) {
  show("MIXED: touch kept AND removed ids, not kept", gone.filter(s => s.k > 0 && s.r > 0 && !isDecl(s)));
  show("NO IDS: not declarations, not kept (decide by hand)", gone.filter(s => s.k === 0 && s.r === 0 && !isDecl(s)));
  show("KEPT but touch removed ids", kept.filter(s => s.r > 0).map(s => Object.assign(s, {head: s.head.slice(0, 30) + " :: " + [...s.ids].filter(x => !keptIds.has(x)).slice(0, 8).join(",")})));
}
if (opt("--emit")) fs.writeFileSync(opt("--emit"), kept.map(s => s.text).join("\n"));
if (opt("--keptlines")) fs.writeFileSync(opt("--keptlines"), JSON.stringify(kept.map(s => [s.line, s.size])));
