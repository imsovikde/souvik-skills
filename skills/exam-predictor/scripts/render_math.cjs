// Pre-render KaTeX at build time. No network, no browser.
//
// Usage:
//   node render_math.cjs <in.json> <out.json> [katex-dir]
//
// Input: JSON array [{id, tex, display}].
// Output: JSON {id: html} with the MathML <annotation> element stripped.
// katex-dir defaults to the KATEX_DIR environment variable, else
// ./node_modules/katex. Render errors are fatal (throwOnError: true).
//
// This file is the predictor-core copy of the readable-pdf render script,
// adapted only to the predictor file layout (it lives in the skill
// scripts/ directory next to build_predictor_pdf.py). The render
// contract is unchanged: KaTeX 0.19.1 renderToString, throwOnError true.
const fs = require("fs");
const path = require("path");

const inPath = process.argv[2];
const outPath = process.argv[3];
const katexDir =
  process.argv[4] ||
  process.env.KATEX_DIR ||
  path.join(process.cwd(), "node_modules", "katex");

if (!inPath || !outPath) {
  console.error("Usage: node render_math.cjs <in.json> <out.json> [katex-dir]");
  process.exit(2);
}

let katex;
try {
  katex = require(katexDir);
} catch (error) {
  console.error("Cannot load KaTeX from " + katexDir + ": " + error.message);
  console.error("Install it with: npm install katex");
  process.exit(2);
}

const items = JSON.parse(fs.readFileSync(inPath, "utf-8"));
const out = {};
for (const it of items) {
  out[it.id] = katex
    .renderToString(it.tex, { throwOnError: true, displayMode: !!it.display })
    .replace(/<annotation[^>]*>.*?<\/annotation>/g, "");
}
fs.writeFileSync(outPath, JSON.stringify(out));
console.log("rendered " + items.length + " equations, 0 errors");
