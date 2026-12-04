#!/usr/bin/env node
// Portable WCAG contrast checker + token exporter. No dependencies.
//
//   node check-contrast.mjs [path/to/globals.css]          # check, exit 1 on failure
//   node check-contrast.mjs [path/to/globals.css] --json    # also write design-tokens.json next to it
//
// It reads the `:root { --x: #hex }` block (light) and the `[data-theme="dark"] { ... }` block (dark) from the
// stylesheet, so the file that ships is the file that is tested. Re-skin the palette, run this, and it tells you
// which role pair stopped being readable. NEVER loosen a threshold to make it pass: change the colour.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const cssPath = resolve(args.find((a) => !a.startsWith("--")) ?? join(here, "globals.css"));
const css = readFileSync(cssPath, "utf8");

// Match the selector only where it starts a rule (line start), never inside `@custom-variant dark (...)`,
// which also mentions [data-theme="dark"] and would otherwise be found first.
function block(selector) {
  const start = [...css.matchAll(/^(\S[^{\n]*?)\s*\{/gm)].find((m) => m[1] === selector);
  if (!start) return {};
  const open = start.index + start[0].length - 1;
  const close = css.indexOf("}", open);
  const out = {};
  for (const m of css.slice(open + 1, close).matchAll(/--([a-z0-9-]+):\s*([^;]+);/g)) out[m[1]] = m[2].trim();
  return out;
}

const light = block(":root");
const dark = { ...light, ...block('[data-theme="dark"]') };

const channel = (c) => {
  const s = c / 255;
  return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
};
const lum = (hex) => {
  const h = hex.replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
};
const ratio = (a, b) => {
  const [x, y] = [lum(a), lum(b)];
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
};

// [foreground token, background token, minimum ratio, what it is]
// 4.5 = normal text (WCAG AA). 3 = large text, UI components, focus ring, input border (WCAG 1.4.11).
const PAIRS = [
  ["text", "surface", 4.5, "body text on card"],
  ["text", "bg", 4.5, "body text on canvas"],
  ["text", "surface-2", 4.5, "body text on soft card / hover row"],
  ["muted", "surface", 4.5, "secondary text on card"],
  ["muted", "bg", 4.5, "secondary text on canvas"],
  ["muted", "surface-2", 4.5, "secondary text on soft card / hover row"],
  ["primary-contrast", "primary", 4.5, "primary button label"],
  ["secondary-contrast", "secondary", 4.5, "secondary button label"],
  ["on-tint", "tint", 4.5, "selected nav item / active chip"],
  ["danger-solid-contrast", "danger-solid", 4.5, "danger button label"],
  ["brand-lime-contrast", "brand-lime", 4.5, "logo mark letters"],
  ["accent", "surface", 4.5, "links / kicker text on card"],
  ["accent", "bg", 4.5, "links / kicker text on canvas"],
  ["ok", "ok-bg", 4.5, "OK badge"],
  ["info", "info-bg", 4.5, "info badge"],
  ["warn", "warn-bg", 4.5, "warning badge"],
  ["danger", "danger-bg", 4.5, "danger badge"],
  ["muted", "neutral-bg", 4.5, "neutral badge"],
  ["danger", "surface", 4.5, "inline error text on card"],
  ["focus", "surface", 3, "focus ring on card"],
  ["focus", "bg", 3, "focus ring on canvas"],
  ["input-border", "surface", 3, "input border (non-text)"],
  // ADVISORY = a documented deviation: reported as WARN, does not fail the run. See docs/ACCESSIBILITY.md "Known deviations".
  ["secondary-border", "secondary", 3, "secondary button outline vs its fill (decorative; label passes 4.5)", true],
  ["chart-bar-active", "surface", 3, "selected bar (non-text)"],
];

let failed = 0;
const rows = [];
for (const [name, t] of [["light", light], ["dark", dark]]) {
  console.log(`\n${name.toUpperCase()}`);
  for (const [fg, bg, min, what, advisory] of PAIRS) {
    if (!t[fg] || !t[bg] || !/^#[0-9a-f]{6}$/i.test(t[fg]) || !/^#[0-9a-f]{6}$/i.test(t[bg])) {
      console.log(`  skip  ${what} (${fg} / ${bg} missing or not #rrggbb)`);
      continue;
    }
    const r = ratio(t[fg], t[bg]);
    const ok = r >= min;
    if (!ok && !advisory) failed++;
    rows.push({ theme: name, fg, bg, min, what, ratio: +r.toFixed(2), ok, advisory: !!advisory });
    console.log(`  ${ok ? "pass" : advisory ? "WARN" : "FAIL"}  ${r.toFixed(2).padStart(5)}:1 (need ${min})  ${what}  ${t[fg]} on ${t[bg]}`);
  }
}

if (args.includes("--json")) {
  const radius = {};
  for (const m of css.matchAll(/--radius-([a-z0-9-]+):\s*([^;]+);/g)) radius[m[1]] = m[2].trim();
  const out = join(dirname(cssPath), "design-tokens.json");
  writeFileSync(out, JSON.stringify({ light, dark, radius, contrast: rows }, null, 2) + "\n");
  console.log(`\nwrote ${out}`);
}

const warned = rows.filter((r) => !r.ok && r.advisory).length;
const passed = rows.filter((r) => r.ok).length;
console.log(
  failed
    ? `\n${failed} pair(s) below threshold (${passed} pass, ${warned} advisory)`
    : `\n${passed} pairs pass, ${warned} advisory (documented deviation), 0 fail`,
);
process.exit(failed ? 1 : 0);
