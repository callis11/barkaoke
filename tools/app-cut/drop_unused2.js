// Remove what nothing reads, exactly where it is declared (by scope, not by name).   node drop_unused2.js IN.html OUT.html
//   - a function declaration nothing calls or mentions
//   - a const / let / var that is never read and never assigned again, when what it is set to has no effect of its
//     own (a value, a function, a lookup; NOT a call, which might do something)
// A name declared at the top of a script only goes when it appears nowhere else in the whole file (other scripts
// and onclick="..." attributes use such names). Repeats until nothing more goes. Prints what went.
const fs = require("fs"), acorn = require("acorn"), walk = require("acorn-walk"), escope = require("eslint-scope");
const [inp, out] = process.argv.slice(2);
function pure(n) {
  if (!n) return true;
  switch (n.type) {
    case "Literal": case "Identifier": case "ThisExpression": case "FunctionExpression": case "ArrowFunctionExpression": case "ClassExpression": return true;
    case "TemplateLiteral": return n.expressions.every(pure);
    case "MemberExpression": return pure(n.object) && (!n.computed || pure(n.property));
    case "UnaryExpression": return n.operator !== "delete" && pure(n.argument);
    case "BinaryExpression": case "LogicalExpression": return pure(n.left) && pure(n.right);
    case "ConditionalExpression": return pure(n.test) && pure(n.consequent) && pure(n.alternate);
    case "ArrayExpression": return n.elements.every(e => !e || (e.type !== "SpreadElement" && pure(e)));
    case "ObjectExpression": return n.properties.every(p => p.type === "Property" && (!p.computed || pure(p.key)) && pure(p.value));
    case "NewExpression": return n.callee.type === "Identifier" && ["Set", "Map", "WeakMap", "WeakSet", "Array", "Object"].includes(n.callee.name) && n.arguments.every(pure);
    case "ParenthesizedExpression": return pure(n.expression);
  }
  return false;
}
const gone = [];
let HTML = "";
function once(code) {
  const ast = acorn.parse(code, {ecmaVersion: 2022, ranges: true, locations: false});
  const sm = escope.analyze(ast, {ecmaVersion: 2022, sourceType: "script"});
  const parents = new Map(); walk.fullAncestor(ast, (n, anc) => { if (anc.length > 1) parents.set(n, anc[anc.length - 2]); });
  const cuts = [];
  for (const scope of sm.scopes) for (const v of scope.variables) {
    // A name at the top of a script is the whole page's: another <script>, or an onclick="..." in the markup, may use
    // it. It only goes when the name appears nowhere else in the whole file.
    if (scope.type === "global" && (HTML.match(new RegExp("(?<![\\w$])" + v.name.replace(/\$/g, "\\$") + "(?![\\w$])", "g")) || []).length !== 1) continue;
    if (v.defs.length !== 1) continue;
    const d = v.defs[0];
    if (d.type === "FunctionName" && d.node.type === "FunctionDeclaration") {
      const outside = v.references.filter(r => !(r.identifier.range[0] >= d.node.range[0] && r.identifier.range[1] <= d.node.range[1]));
      if (!outside.length) cuts.push([d.node, "function " + v.name]);
    } else if (d.type === "Variable" && d.node.type === "VariableDeclarator" && d.node.id.type === "Identifier") {
      const refs = v.references.filter(r => !(r.init && r.identifier === d.node.id));
      const decl = d.parent, p = parents.get(decl);
      if (refs.length || !pure(d.node.init) || !p || (p.type !== "BlockStatement" && p.type !== "Program")) continue;
      cuts.push([decl.declarations.length === 1 ? decl : d.node, decl.kind + " " + v.name, decl]);
    }
  }
  if (!cuts.length) return null;
  cuts.sort((a, b) => b[0].range[0] - a[0].range[0]);
  let lastStart = Infinity;
  for (const [n, what, decl] of cuts) {
    let [a, e] = n.range;
    if (n.type === "VariableDeclarator") {                 // one of several in a "const a = 1, b = 2;"
      const i = decl.declarations.indexOf(n);
      if (i > 0) a = decl.declarations[i - 1].range[1]; else e = decl.declarations[1].range[0];
    } else {
      const ls = code.lastIndexOf("\n", a - 1) + 1, le = code.indexOf("\n", e);
      const before = code.slice(ls, a), after = code.slice(e, le < 0 ? code.length : le);
      if (!before.trim() && (!after.trim() || /^\s*\/\/.*$/.test(after))) { a = ls; e = le < 0 ? code.length : le + 1; }
    }
    if (e > lastStart) continue;                           // overlaps the cut just made: next round
    gone.push(what); code = code.slice(0, a) + code.slice(e); lastStart = a;
  }
  return code;
}
const html = fs.readFileSync(inp, "utf8");
HTML = html;
const result = html.replace(/(<script>)([\s\S]*?)(<\/script>)/g, (m, a, code, z) => {
  for (let i = 0; i < 30; i++) { const next = once(code); if (next === null) break; try { acorn.parse(next, {ecmaVersion: 2022}); } catch (e) { console.log('BROKE near:', JSON.stringify(next.slice(e.pos - 200, e.pos + 80))); console.log('last removed:', gone.slice(-6)); throw e; } code = next; }
  return a + code + z;
});
fs.writeFileSync(out, result);
console.log("nothing read these, removed (" + gone.length + "): " + gone.join(", "));
