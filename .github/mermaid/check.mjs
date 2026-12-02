import { JSDOM } from "jsdom";
import { readFileSync } from "node:fs";
const dom = new JSDOM("<!doctype html><html><body></body></html>");
for (const k of ["window","document","Element","HTMLElement","Node","DOMParser","navigator"]) globalThis[k] ??= k === "window" ? dom.window : dom.window[k];
const { default: mermaid } = await import("mermaid");
let bad = 0;
for (const f of process.argv.slice(2)) {
  const blocks = [...readFileSync(f, "utf8").matchAll(/```mermaid\n([\s\S]*?)\n```/g)].map(m => m[1]);
  if (!blocks.length) { console.log(`FAIL ${f}: no mermaid block`); bad++; continue; }
  for (const b of blocks) {
    try { const r = await mermaid.parse(b); console.log(`ok ${f} (${r.diagramType})`); }
    catch (e) { console.log(`FAIL ${f}: ${e.message.split("\n").slice(0,3).join(" | ")}`); bad++; }
  }
}
process.exit(bad ? 1 : 0);
