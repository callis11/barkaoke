// Style clean-up for a cut page:  node css_prune.js IN.html OUT.html [class-always-on ...]
//  1. a selector that names an id, class, tag or data-attribute found nowhere else in the page (markup or script)
//     can never match: it goes, and a rule with no selectors left goes with it (and an empty @media, an unused
//     @keyframes, an unused @font-face);
//  2. the classes given on the command line are always on <body> in this page ("standin", "simple"): they are taken
//     out of the selectors ("body.standin #x" becomes "#x"; ":not(.standin)" can never match and goes). A class
//     given as "!name" is NEVER on in this page: a selector with it can never match, and ":not(.name)" always does.
// The formatting of what stays is untouched. Prints what went.
const fs = require("fs"), postcss = require("postcss"), sp = require("postcss-selector-parser");
const [inp, out, ...flags] = process.argv.slice(2);
const always = flags.filter(f => !f.startsWith("!")), never = flags.filter(f => f.startsWith("!")).map(f => f.slice(1));   // "!name": a class that is NEVER on in this page
const html = fs.readFileSync(inp, "utf8");
const rest = html.replace(/<style>[\s\S]*?<\/style>/g, "");
const words = new Set(rest.match(/[A-Za-z_][\w-]*/g));
rest.match(/[A-Za-z_]\w*/g).forEach(w => words.add(w));            // (also the pieces of a-b-c names: class names built in script)
const camel = s => s.replace(/-([a-z])/g, (m, c) => c.toUpperCase());
// class names the script builds from pieces ("g${grade}" -> gA, gB...): a class that starts with such a piece may be one
const pieces = [...new Set([...rest.matchAll(/class=\\?"([^"]*)/g)].flatMap(m => [...m[1].matchAll(/([A-Za-z][\w-]*)\$\{/g)].map(x => x[1]))
  .concat([...rest.matchAll(/(?:className = |classList\.\w+\()["'`]([A-Za-z][\w-]*)["'`] \+/g)].map(m => m[1])))];
// an id is real only where the page makes one: id="x" in the markup (or in markup the script writes), or .id = "x"
const ids = new Set([...rest.matchAll(/(?<![\w-])id=\\?["']([^"'\\$]+)\\?["']/g)].map(m => m[1]).concat([...rest.matchAll(/\.id = ["']([^"']+)["']/g)].map(m => m[1])));
if (/(?<![\w-])id=\\?["'][^"']*\$\{/.test(rest)) { console.log("an id is built from pieces somewhere: ids are checked as plain words instead"); rest.match(/[A-Za-z_][\w-]*/g).forEach(w => ids.add(w)); }
// a class is real only where the page can put one on an element: class="..." in the markup (or in markup the script
// writes), classList / className in the script, a selector the script looks for, or any short quoted string in the
// script (a class name kept in a variable). Words that only appear in the page's text or comments don't count.
const script = [...rest.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]).join("\n");
const classWords = new Set();
const addAll = t => (t.match(/[A-Za-z_][\w-]*/g) || []).forEach(w => classWords.add(w));
for (const m of rest.matchAll(/class=\\?"((?:[^"$]|\$\{(?:[^{}]|\{[^{}]*\})*\}|\$)*)/g)) addAll(m[1]);      // (the pieces inside ${...} too: class="dn${x ? " rz" : ""}")
for (const m of script.matchAll(/(["'`])(\s*[A-Za-z][\w-]*(?: [A-Za-z][\w-]*){0,4}\s*)\1/g)) addAll(m[2]);
for (const m of script.matchAll(/(?:querySelector(?:All)?|closest|matches|\$)\(\s*["'`]([^"'`]*)["'`]/g)) (m[1].match(/\.[A-Za-z_][\w-]*/g) || []).forEach(w => classWords.add(w.slice(1)));
const seen = name => classWords.has(name) || pieces.some(p => name.startsWith(p) && name.length <= p.length + 12);
const gone = [];
let folded = 0;

function check(selector) {           // -> the selector to keep (maybe changed), or null when it can never match
  let dead = false;
  const tree = sp(root => {
    root.walk(n => {
      if (dead) return;
      let inNot = false;
      for (let p = n.parent; p; p = p.parent) if (p.type === "pseudo" && /^:(not|is|where|has)$/.test(p.value)) inNot = p.value;
      if (n.type === "class" && never.includes(n.value)) {
        if (inNot === ":not") { let q = n.parent; while (q && !(q.type === "pseudo" && q.value === ":not")) q = q.parent; if (q) { q.remove(); folded++; } return; }   // :not(.never) is always true
        dead = true; return;
      }
      if (n.type === "class" && always.includes(n.value)) {
        if (inNot === ":not") { dead = true; return; }
        n.remove(); folded++;
        return;
      }
      if (inNot) return;                                           // (what's inside :not() can't make the selector dead)
      if (n.type === "id" && !ids.has(n.value)) dead = true;
      else if (n.type === "class" && !seen(n.value)) dead = true;
      else if (n.type === "tag" && !/^(html|body|\*)$/i.test(n.value) && !new RegExp("<" + n.value + "[\\s>/]|createElement\\([\"']" + n.value, "i").test(rest)) dead = true;
      else if (n.type === "attribute") {
        const a = n.attribute, v = n.value;
        const nameSeen = rest.includes(a) || (a.startsWith("data-") && new RegExp("dataset\\." + camel(a.slice(5)) + "\\b").test(rest));
        if (!nameSeen) dead = true;
        else if (v != null && v !== "" && !rest.includes(v)) dead = true;
      }
    });
    if (dead) return;
  });
  const before = selector;
  let after = tree.processSync(selector);
  if (dead) return null;
  if (after !== before) after = after.replace(/^body\s+(?=[^\s>+~])/, "").trim();   // "body #x" after folding "body.standin #x" -> "#x"
  return after;
}

let nStyle = 0;
const result = html.replace(/(<style>)([\s\S]*?)(<\/style>)/g, (m, a, css, z) => {
  nStyle++;
  const root = postcss.parse(css);
  const removed = new Set();
  const kill = node => { removed.add(node); gone.push(node.type === "rule" ? node.selector.replace(/\s+/g, " ") : "@" + node.name + " " + node.params);
    const nx = node.next(); if (nx && nx.type === "comment" && !/\n/.test(nx.raws.before || "")) nx.remove();      // its comment on the same line
    node._dead = true; };
  root.walkRules(rule => {
    if (rule.parent.type === "atrule" && /keyframes$/.test(rule.parent.name)) return;
    const keep = [];
    for (const s of rule.selectors) { const k = check(s); if (k === null) gone.push("  (one of several) " + s.replace(/\s+/g, " ")); else keep.push(k); }
    if (!keep.length) { gone.pop(); for (let i = 1; i < rule.selectors.length; i++) gone.pop(); kill(rule); }
    else if (keep.join(",") !== rule.selectors.join(",")) {
      rule.selector = keep.join(", ");
    }
  });
  // leading comments (on lines of their own) whose rules all went
  root.walkComments(c => {
    if (!/\n/.test(c.raws.before || "") && c.prev()) return;
    let n = c.next(), any = false, allDead = true;
    while (n && n.type !== "comment") { any = true; if (!n._dead) allDead = false; n = n.next(); }
    if (any && allDead) c._dead = true;
  });
  root.walk(n => { if (n._dead) n.remove(); });
  let again = true;
  while (again) { again = false;
    root.walkAtRules(at => {
      if (/^(media|supports)$/.test(at.name) && at.nodes && !at.nodes.some(n => n.type !== "comment")) { gone.push("@" + at.name + " " + at.params + " (empty)"); at.remove(); again = true; } });
  }
  const text = () => root.toString();
  root.walkAtRules(/keyframes$/, at => { const name = at.params.trim(); const others = text().split("@" + at.name + " " + at.params).join(""); if (!new RegExp("\\b" + name + "\\b").test(others) && !words.has(name)) { gone.push("@keyframes " + name); at.remove(); } });
  root.walkAtRules("font-face", at => { let fam = ""; at.walkDecls("font-family", d => { fam = d.value.replace(/["']/g, "").trim(); });
    let used = false; root.walkDecls(d => { if (d.parent !== at && /^font(-family)?$/.test(d.prop) && d.value.includes(fam)) used = true; });
    if (!used && !rest.includes(fam)) { gone.push("@font-face " + fam); at.remove(); } });
  return a + root.toString() + z;
});
fs.writeFileSync(out, result);
console.log("name pieces built in script: " + pieces.join(" ")); console.log(gone.length + " rules or selectors went; " + folded + " always-on classes folded; " + nStyle + " style block(s); " + html.split("\n").length + " -> " + result.split("\n").length + " lines");
fs.writeFileSync(out + ".gone.txt", gone.join("\n") + "\n");
