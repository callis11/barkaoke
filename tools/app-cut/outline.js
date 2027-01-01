const acorn = require("acorn"), fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const re = /<script>([\s\S]*?)<\/script>/g; let m, k = 0;
while ((m = re.exec(html))) {
  k++; const code = m[1], base = html.slice(0, m.index).split("\n").length;
  const ast = acorn.parse(code, {ecmaVersion: 2022, locations: true});
  const rows = ast.body.map(n => {
    let name = n.type;
    if (n.type === "FunctionDeclaration") name = "fn " + n.id.name;
    else if (n.type === "VariableDeclaration") name = n.kind + " " + n.declarations.map(d => d.id.name || "{…}").join(",").slice(0, 40);
    else if (n.type === "ExpressionStatement") name = "expr " + code.slice(n.start, Math.min(n.end, n.start + 46)).replace(/\s+/g, " ");
    return [base + n.loc.start.line - 1, n.loc.end.line - n.loc.start.line + 1, name];
  });
  console.log(`script ${k}: ${ast.body.length} top-level statements, starts at line ${base}`);
  const big = rows.filter(r => r[1] >= 40).sort((a, b) => a[0] - b[0]);
  console.log("  statements of 40+ lines: " + big.map(r => `${r[0]}(+${r[1]}) ${r[2]}`).join(" | "));
  const kinds = {}; rows.forEach(r => { const t = r[2].split(" ")[0]; kinds[t] = (kinds[t] || 0) + 1; });
  console.log("  kinds:", JSON.stringify(kinds));
}
