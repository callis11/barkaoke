// Static checks for a page: every name the script uses is defined, and every #id it asks for exists in the page.
const {ESLint} = require("eslint"), fs = require("fs");
(async () => {
  const html = fs.readFileSync(process.argv[2], "utf8");
  const code = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]).join("\n;\n");
  const eslint = new ESLint({useEslintrc: false, overrideConfig: {parserOptions: {ecmaVersion: 2022}, env: {browser: true, es2021: true},
    rules: {"no-undef": "error", "no-unused-vars": ["warn", {args: "none", caughtErrors: "none"}]}}});
  const res = await eslint.lintText(code);
  const msgs = res[0].messages;
  const undef = {}, unused = {};
  msgs.forEach(m => { const name = (m.message.match(/'([^']+)'/) || [])[1]; if (m.ruleId === "no-undef") undef[name] = (undef[name] || 0) + 1; else if (m.ruleId === "no-unused-vars") unused[name] = m.line; else console.log("OTHER", m.line, m.message); });
  console.log("UNDEFINED names:", JSON.stringify(undef));
  console.log("unused names:", Object.keys(unused).join(" "));
  const ids = new Set([...html.matchAll(/\bid=\\?"([^"\\]+)\\?"/g)].map(m => m[1]));
  const miss = {};
  for (const m of code.matchAll(/(?:\$|querySelector|querySelectorAll|closest)\(\s*[`"']([^`"']*)[`"']/g)) for (const x of m[1].matchAll(/#([A-Za-z][\w-]*)/g)) if (!ids.has(x[1])) miss[x[1]] = (miss[x[1]] || 0) + 1;
  for (const m of code.matchAll(/getElementById\(\s*["']([^"']+)["']\)/g)) if (!ids.has(m[1])) miss[m[1]] = (miss[m[1]] || 0) + 1;
  console.log("ids the script asks for that the page doesn't have:", JSON.stringify(miss));
})();
