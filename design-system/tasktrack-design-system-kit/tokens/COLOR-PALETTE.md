# Colour palette (TaskTrack / InternTrack)

Every value below was read from `tokens/globals.css`. The contrast column was computed by
`node tokens/check-contrast.mjs tokens/globals.css` (WCAG 2.x relative luminance), not typed by hand.
Machine-readable copy: `design-tokens.json` (light, dark, radius, and the full contrast table).

The palette is a **Google Material-style tonal blue**: one brand blue, pale tints of it for "selected",
neutral greys for surfaces, and four semantic status hues (green, grey-blue, amber, red).

## Roles

| Role (CSS var / Tailwind utility) | Light | Dark | Used for |
|---|---|---|---|
| `--bg` `bg-bg` | `#f8fafd` | `#131314` | Page canvas behind the cards |
| `--surface` `bg-surface` | `#ffffff` | `#1f2023` | Cards, inputs, drawer, dialogs, toasts, header buttons |
| `--surface-2` `bg-surface-2` | `#f0f4f9` | `#282a2c` | Hover rows, soft cards (`it-card-soft`), ghost-button hover |
| `--border` `border-border` | `#dadce0` | `#444746` | Card border, dividers (`divide-border`), drawer edge |
| `--text` `text-text` | `#1f1f1f` | `#e3e3e3` | Body text |
| `--muted` `text-muted` | `#444746` | `#c4c7c5` | Secondary text, hints, captions (`.it-muted`) |
| `--primary` `bg-primary` | `#0b57d0` | `#a8c7fa` | The one main action per area; logo tile in the drawer |
| `--primary-contrast` | `#ffffff` | `#062e6f` | Label on `primary` |
| `--secondary` | `#d3e3fd` | `#0842a0` | Secondary button fill |
| `--secondary-contrast` | `#041e49` | `#d3e3fd` | Label on `secondary` |
| `--secondary-border` | `#a8c7fa` | `#a8c7fa` | Secondary button outline |
| `--tint` / `--on-tint` | `#d3e3fd` / `#041e49` | `#0842a0` / `#d3e3fd` | "You are here": active nav item, active mobile tab, selected chip |
| `--brand-lime` / `--brand-lime-contrast` | `#0b57d0` / `#ffffff` | `#a8c7fa` / `#062e6f` | Logo mark tile (name is historical — it is **blue**, see Quirks) |
| `--accent` `text-accent` | `#0b57d0` | `#a8c7fa` | Links, kicker text, in-text highlights |
| `--accent-data` | `#0b57d0` | `#a8c7fa` | Numbers/amounts (same value as accent today) |
| `--focus` | `#0b57d0` | `#a8c7fa` | 2 px focus ring |
| `--input-border` | `#747775` | `#8e918f` | Border of inputs, selects, textareas |
| `--ok` / `--ok-bg` | `#146c2e` / `#c4eed0` | `#c4eed0` / `#0a3818` | Success: verified, published, passed |
| `--info` / `--info-bg` | `#444746` / `#e8eaed` | `#c4c7c5` / `#333537` | In progress / informational |
| `--warn` / `--warn-bg` | `#8a5300` / `#ffdea6` | `#ffdea6` / `#6b3f00` | Needs attention: submitted, due today, high priority |
| `--danger` / `--danger-bg` | `#b3261e` / `#f9dedc` | `#f2b8b5` / `#8c1d18` | Error, blocked, overdue, urgent |
| `--danger-solid` / `-contrast` | `#b3261e` / `#ffffff` | `#f2b8b5` / `#601410` | Destructive (red) button |
| `--neutral-bg` | `#f0f4f9` | `#2b2c2f` | Neutral badge fill |
| `--chart-bar` / `--chart-bar-active` | `#d3e3fd` / `#0b57d0` | `#282a2c` / `#a8c7fa` | Resting vs selected data mark |
| `--chart-green` `--chart-beige` `--chart-tosca` `--chart-purple` `--chart-red` | `#6dd58c` `#f8c471` `#4fd1c5` `#c3a6ff` `#f87171` | same | Categorical chart hues (never the only signal) |
| `--popup-shadow` | `0 8px 10px -6px rgb(31 31 31/.1), 0 20px 25px -5px rgb(31 31 31/.12)` | `…rgb(0 0 0/.5)` | Only on floating things |

## Status tones (supplemental — always add text and a glyph)

| Tone | Pair | Used for |
|---|---|---|
| `ok` | `ok` on `ok-bg` | Verified complete, published, passed |
| `info` | `info` on `info-bg` | In progress, informational |
| `warn` | `warn` on `warn-bg` | Submitted/awaiting review, changes requested, due today, high priority |
| `danger` | `danger` on `danger-bg` | Blocked, overdue, urgent, errors |
| `neutral` | `muted` on `neutral-bg` | Not started, low priority, counts, due later |

## Contrast results (computed; 47 pass, 1 advisory, exit code 0)

Minimum 4.5:1 for text, 3:1 for non-text UI (focus ring, input border, selected mark).

| Pair | Light | Dark |
|---|---|---|
| text on surface | 16.48 | 12.69 |
| text on bg | 15.76 | 14.47 |
| text on surface-2 | 14.92 | 11.22 |
| muted on surface | 9.39 | 9.56 |
| muted on bg | 8.98 | 10.90 |
| muted on surface-2 | 8.51 | 8.45 |
| primary-contrast on primary | 6.39 | 7.50 |
| secondary-contrast on secondary | 12.57 | 7.04 |
| on-tint on tint | 12.57 | 7.04 |
| danger-solid-contrast on danger-solid | 6.54 | 7.66 |
| accent on surface / on bg | 6.39 / 6.11 | 9.48 / 10.80 |
| ok on ok-bg | 5.13 | 10.36 |
| info on info-bg | 7.79 | 7.23 |
| warn on warn-bg | 4.90 | 6.96 |
| danger on danger-bg | 5.14 | 5.34 |
| danger on surface (inline error text) | 6.54 | 9.54 |
| muted on neutral-bg | 8.51 | 8.19 |
| focus ring on surface / bg (≥3) | 6.39 / 6.11 | 9.48 / 10.80 |
| input border on surface (≥3) | **4.53** (lowest hard pass) | 5.12 |
| selected bar on surface (≥3) | 6.39 | 9.48 |
| secondary outline vs its fill (≥3) — **ADVISORY** | **1.32 (WARN)** | 5.32 |

**Known deviation:** in light mode the secondary button's outline (`#a8c7fa`) sits on its own fill (`#d3e3fd`)
at 1.32:1. The outline is decorative; the button is identified by its label (12.57:1) and its fill. It is
recorded as advisory in `check-contrast.mjs`, not hidden. If you need the outline itself to be a perceivable
boundary, darken `--secondary-border` in light mode until the pair reaches 3:1.

## Quirks in the source (keep knowingly, or rename in a new project)

* `--brand-lime` / `bg-brand-lime` is **blue**. The name is left over from an earlier lime palette. In a new
  project you may rename it `--brand` everywhere (CSS, `@theme inline`, components) — do it in one commit.
* `--accent`, `--accent-data`, `--focus` and `--primary` currently share one value (`#0b57d0` / `#a8c7fa`).
  They are separate roles on purpose so a brand can split them later.
* The chart hue variables (`--chart-green` …) are consumed directly as `var(--chart-green)` in SVG, they are
  not Tailwind colours, and they are identical in light and dark.
