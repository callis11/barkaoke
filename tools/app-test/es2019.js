// Does every inline script of a page parse as ES2019 (no ??, ?., ||= ...)?  node es2019.js page.html
const acorn = require("acorn"), fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
let n = 0;
for (const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) { acorn.parse(m[1], {ecmaVersion: 2019}); n++; }
console.log(n + " scripts parse as ES2019");
