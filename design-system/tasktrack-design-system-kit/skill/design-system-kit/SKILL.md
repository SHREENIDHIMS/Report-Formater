---
name: tasktrack-design-system-kit
description: Apply the "TaskTrack" design system (pale blue-grey canvas, white bordered 12px cards, one Google-style brand blue with a pale tint for selected, pill buttons, docked left drawer plus phone tab bar, it-* component classes, Google Sans Flex, light/dark via data-theme, WCAG AA) to a new or existing Next.js + Tailwind v4 app. Use when asked to design, theme, restyle or build the UI, dashboard, shell, forms, lists or components for a project, to generate design tokens or a globals.css, to re-skin the palette, or to audit contrast and accessibility against this system.
---

# TaskTrack Design System Kit — skill

You build UIs with one documented design system. **Do not invent a new visual language.** Use this kit's
tokens, classes and patterns; change only what the project's brand needs; prove accessibility with the
bundled script.

## 0. Locate the kit
The kit is the folder `tasktrack-design-system-kit/` (this file is `skill/design-system-kit/SKILL.md` inside
it; the user may also give you its path directly — **use the path they give**). Read in this order:

```
DESIGN-SYSTEM.md                   ← master explanation (start here)
tokens/globals.css                 ← source of truth: every colour, radius, shadow, font, dark theme, it-* classes
tokens/COLOR-PALETTE.md            ← roles, light/dark values, computed contrast table
docs/COMPONENTS.md                 ← exact anatomy/classes for every component
docs/PAGE-PATTERNS.md              ← how dashboards, lists, details, forms, auth pages are composed
docs/LAYOUT-AND-SHELL.md           ← root layout, drawer, header, phone tab bar, offset rule
docs/FEEDBACK-DIALOGS-TOASTS.md    ← useConfirm / useToast (never window.alert/confirm)
docs/ACCESSIBILITY.md, TYPOGRAPHY-AND-ICONS.md, DARK-MODE-AND-THEMING.md, BUILD-PLAYBOOK.md
reference-components/              ← working React source: ui/Icon, layout/NavigationChrome, feedback/*, patterns/*
templates/layout.tsx, DEPENDENCIES.md
```
If the folder cannot be found, ask the user for the path; the essentials are repeated in §3.

## 1. Decide the mode (ask only if truly ambiguous)
| Situation | Do |
|---|---|
| New project | Run §4 in order |
| Existing app, restyle | §4 steps 1–3 first, then migrate screens one at a time; **no behaviour changes**; keep accessible names |
| New brand colours | Re-skin per `docs/DARK-MODE-AND-THEMING.md`: edit role **values** only |
| Audit | Run the contrast script; walk the `docs/ACCESSIBILITY.md` checklist |

## 2. Hard rules (never break)
1. **No hex values in components.** Use role utilities (`bg-surface text-text text-muted border-border text-accent bg-tint text-on-tint bg-ok-bg text-ok …`) and the `it-*` classes.
2. Cards = `.it-card` (surface + 1 px border + 12 px radius + 24 px padding). **No shadow.** Soft notices/empty states = `.it-card-soft`. Never nest an `it-card` in an `it-card`. Shadow (`shadow-popup`) only on floating things (menus, dialog, toast, phone tab bar).
3. Radii: card 12, control/chip 8, buttons/nav items/avatars `rounded-full`, dialog 24, toast 16.
4. **One** `it-button-primary` per region; secondary/ghost/neutral for the rest; `it-button-danger` only in a destructive confirm.
5. **Blue means something:** solid `primary` = main action; `tint`/`on-tint` = selected/"you are here"; `accent` = links and kickers. No second brand colour.
6. Status = **word + glyph + tone** (`it-badge it-badge-ok|info|warn|danger|neutral`). Never colour alone.
7. Muted text is solid `text-muted` / `.it-muted` — never opacity.
8. Inputs: `it-field` inside a visible `it-field-label` (label wraps the control, "(optional)" in text), ≥ 44 px, 16 px font. Free text uses `<textarea>`. Errors as text with `aria-invalid` + `aria-describedby`.
9. Touch targets ≥ 44 px; no horizontal page scroll at 390 px; dense tables become card lists on phones.
10. Dark mode = `data-theme="dark"` + the pre-paint script; every component works in both themes (no per-component dark code).
11. **Never** `window.alert/confirm/prompt`. Ask with `useConfirm()`, report results with `useToast()`; keep field validation, conflicts, autosave status and empty states inline.
12. `prefers-reduced-motion` honoured; 2 px `--focus` ring on `:focus-visible` — never remove.
13. Pages: skip link first, `<main id="main">`, one `<h1>` (`it-page-title`) under a `it-kicker`, sections as `<section aria-labelledby>` with `it-section-title`.
14. Keep accessible names/roles stable on restyle; if one must change, update its test in the same commit.
15. Any new colour = a role pair in **both** themes + a line in `tokens/check-contrast.mjs`.
16. Every data view has loading, empty, error and populated states.

## 3. The system at a glance (fallback if docs are unavailable)
**Light:** bg `#f8fafd` · surface `#ffffff` · surface-2 `#f0f4f9` · border `#dadce0` · text `#1f1f1f` · muted `#444746` · primary `#0b57d0` (label `#fff`) · secondary `#d3e3fd` (label `#041e49`, border `#a8c7fa`) · tint `#d3e3fd` / on-tint `#041e49` · accent/focus `#0b57d0` · input-border `#747775` · ok `#146c2e/#c4eed0` · info `#444746/#e8eaed` · warn `#8a5300/#ffdea6` · danger `#b3261e/#f9dedc` (solid button `#b3261e`, label `#fff`) · neutral-bg `#f0f4f9`.
**Dark:** bg `#131314` · surface `#1f2023` · surface-2 `#282a2c` · border `#444746` · text `#e3e3e3` · muted `#c4c7c5` · primary `#a8c7fa` (label `#062e6f`) · tint `#0842a0` / on-tint `#d3e3fd` · accent/focus `#a8c7fa` · input-border `#8e918f` · ok `#c4eed0/#0a3818` · info `#c4c7c5/#333537` · warn `#ffdea6/#6b3f00` · danger `#f2b8b5/#8c1d18`.
**Shape:** card 12 · control/chip 8 · pill 999 · dialog 24 · toast 16. **Shadow-popup:** `0 8px 10px -6px rgb(31 31 31/.1), 0 20px 25px -5px rgb(31 31 31/.12)`.
**Type:** Google Sans Flex (`--font-geist-sans`); page title clamp(28–36 px)/600; section title 20/600; body 16; labels/buttons/tables 14; badges/kickers/captions 12; kicker uppercase +.12em in `accent`.
**Shell:** docked drawer 256 px (72 collapsed) at `≥1024`, content `padding-left` 256/72 via `body:has(.desktop-rail) .app-content`; header with theme toggle + `<details>` account menu; phone tab bar `fixed inset-x-3 bottom-3`; `<main>` `max-w-[100rem] px-4 sm:px-6 lg:pr-12`, bottom padding 112 px on phones.
**Icons:** in-repo `Icon` (24 px viewBox, stroke 1.7, `aria-hidden`); badge glyphs are text characters (`✓ ! ◐ ↗ ○ ‼ ↑ ↓`).

## 4. Procedure (new project)
1. **Stack.** Next.js (App Router) + Tailwind **v4** + TypeScript (`templates/DEPENDENCIES.md`). Add no UI-kit/chart/icon library.
2. **Tokens.** Copy `tokens/globals.css` → `src/app/globals.css`. Brand differs? Change role **values** only.
3. **Layout + feedback.** `templates/layout.tsx` (font vars, pre-paint theme script, skip link, `<FeedbackProvider>`), copy `reference-components/feedback/*` and `ui/Icon.tsx`.
4. **Shell.** Copy `layout/NavigationChrome.tsx`; write the project's nav list/icon map; change logo letters, name, storage prefix.
5. **Pages.** Compose with `it-*` classes per `docs/PAGE-PATTERNS.md`; recreate domain badges from `patterns/StatusBadge.tsx` with the project's enums.
6. **Verify (run it, report numbers):**
   - `node <kit>/tokens/check-contrast.mjs src/app/globals.css` → must exit 0 (fix by changing a colour, not a threshold)
   - project lint, type-check, tests, build
   - look at 1440 / 1024 / 768 / 390 px × light/dark (Chrome MCP or Playwright); no horizontal scroll at 390
   - keyboard pass + the `docs/ACCESSIBILITY.md` checklist

## 5. Output expectations
When you finish, state: which phase/files changed; the contrast result (pass count + exit code); the widths
and themes you **actually looked at**; anything you derived rather than took from the kit; any
accessible-name changes. Do not claim "done" if a state (loading / empty / error / dark / 390 px) is unchecked.

## 6. Known pitfalls
* `--brand-lime` is **blue** (historic name); `--font-geist-sans` holds Google Sans Flex. Keep or rename in one deliberate commit.
* Forget the `.app-content` offset rule and the fixed drawer covers the page.
* `localStorage` can throw — always `try/catch`; render correctly without it.
* Locate the dark block in CSS with a line-start match, not `indexOf('[data-theme="dark"]')` (it first hits `@custom-variant`).
* Client `maxLength` must match the server (zod) limit — change both together.
* If the kit sits inside a repo, exclude it from ESLint/tsc/Prettier; `reference-components/*` import modules that do not exist in the new project.
* Light secondary-button outline vs fill is 1.32:1 (documented advisory, label passes 12.57:1).
