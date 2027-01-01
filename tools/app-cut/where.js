const {ESLint} = require("eslint"), fs = require("fs");
(async () => {
  const html = fs.readFileSync(process.argv[2], "utf8"); const L = html.split("\n");
  const starts = []; let off = 0;
  const blocks = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  const eslint = new ESLint({useEslintrc: false, overrideConfig: {parserOptions: {ecmaVersion: 2022}, env: {browser: true, es2021: true}, rules: {"no-unused-vars": ["warn", {args: "none", caughtErrors: "none"}]}}});
  for (const b of blocks) {
    const base = html.slice(0, b.index).split("\n").length;
    const res = await eslint.lintText(b[1]);
    for (const m of res[0].messages) if (m.ruleId === "no-unused-vars") { const ln = base + m.line - 1; console.log(ln + ": " + (m.message.match(/'([^']+)'/) || [])[1] + " :: " + L[ln - 1].trim().slice(0, 150)); }
  }
  for (const id of process.argv.slice(3)) L.forEach((l, i) => { if (l.includes("#" + id)) console.log(`${i + 1}: #${id} :: ` + l.trim().slice(0, 200)); });
})();
