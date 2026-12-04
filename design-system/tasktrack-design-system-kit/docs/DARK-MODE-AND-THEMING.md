# Dark mode and re-skinning

## How the theme works

1. `:root` in `globals.css` holds the light values as CSS variables; `[data-theme="dark"]` overrides **only the
   values** (same role names). `color-scheme: light|dark` is set in each block so native controls follow.
2. `@custom-variant dark (&:where([data-theme="dark"], [data-theme="dark"] *));` makes Tailwind's `dark:`
   prefix follow the attribute (used for the sun/moon toggle icons).
3. A tiny inline script in `<head>` (see `templates/layout.tsx`) sets `data-theme` **before paint**: stored
   choice (`localStorage`) → else OS `prefers-color-scheme`. All storage access is in `try/catch`.
4. The header toggle flips `document.documentElement.dataset.theme` and stores the choice.
5. Components use role utilities, so they work in both themes with no per-component dark code. The only
   `dark:` classes in the source are the two icon swaps.

## Dark theme rules (how the values were derived — repeat them when re-skinning)

* Canvas is near-black, not pure black (`#131314`); cards one step lighter (`#1f2023`); `surface-2` another
  step (`#282a2c`); borders `#444746`.
* The brand blue **inverts to its light tonal step** (`#0b57d0` → `#a8c7fa`) and its label flips to the dark
  tone (`#062e6f`). The tint becomes the deep blue (`#0842a0`) with a pale label (`#d3e3fd`).
* Status pairs swap roles: foreground becomes the pale tone and the background the deep tone
  (ok `#c4eed0` on `#0a3818`; warn `#ffdea6` on `#6b3f00`; danger `#f2b8b5` on `#8c1d18`).
* Shadows turn black at 50 % (they barely show on dark; borders and surface steps carry the depth).
* Keep the same 3:1 / 4.5:1 thresholds. Re-run the script after every change.

## Re-skin recipe (new brand)

1. Pick: canvas, surface, surface-2, border, text, muted, **one brand hue** (primary + its pale tint),
   input-border, and four status pairs (dark foreground + light tint) for ok / info / warn / danger.
2. Edit only the **values** in `:root`. Do not rename roles (rename `--brand-lime` → `--brand` only as one
   deliberate commit across CSS, `@theme inline` and components).
3. Write the dark block by inverting luminance (rules above).
4. Optionally change `--radius-card/chip/control` — these three numbers re-shape the whole app.
5. Replace chart hues so adjacent hues differ in lightness as well as hue.
6. `node tokens/check-contrast.mjs src/app/globals.css --json` → fix any FAIL by changing the colour, never
   the threshold. Commit the regenerated `design-tokens.json`.
7. Update: logo letters/tile, `metadata.themeColor`, storage-key prefix, product name in `aria-label`s,
   font import if the brand has its own.

## Adding a new colour role

CSS var in `:root` + override in `[data-theme="dark"]` + `--color-<name>: var(--<name>)` in `@theme inline` +
a pair in `check-contrast.mjs` (and the table in `tokens/COLOR-PALETTE.md`).

## Gotchas

* Locate the dark block with a **line-start** match, not `indexOf('[data-theme="dark"]')` — the first
  occurrence is inside `@custom-variant dark (...)` (the contrast script handles this).
* `localStorage` can throw (private mode, blocked storage): never read/write it without `try/catch`, and
  render correctly without it.
* The two `prefers-reduced-motion` blocks in `globals.css` disable all animation — leave them.
* `dialog::backdrop` is not themed (same dim in both modes) on purpose.
