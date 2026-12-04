# TaskTrack Design System Kit

A portable design system extracted from **TaskTrack / InternTrack** (Next.js 16 · React 19 · Tailwind CSS v4).
Pale blue-grey canvas, white bordered 12 px cards, one Google-style brand blue with a pale tint for "selected",
pill buttons, a docked left drawer (phone: floating tab bar), `it-*` component classes, Google Sans Flex, full
light/dark theming, WCAG 2.2 AA, and a designed confirm card + toasts instead of browser pop-ups.

It is built from **real, running code**: every value was read from `src/app/globals.css` and
`src/components/**`, and the contrast numbers are re-computed by a script (47 pairs pass, 1 documented
advisory, exit 0), not typed by hand.

## Use it on any project — paste this

> Use the design system kit in `design-system/tasktrack-design-system-kit/`.
> Read `skill/design-system-kit/SKILL.md` first, then `DESIGN-SYSTEM.md`, and build the UI with its tokens,
> `it-*` classes and patterns. Do not invent a new visual language. Run `tokens/check-contrast.mjs` and report
> the result.

(In this repository the kit is checked in so every contributor builds from the same rules. The web app’s tooling does not compile `reference-components/`.)

## What is in this folder

```
tasktrack-design-system-kit/
├── README.md                          ← you are here
├── DESIGN-SYSTEM.md                   ← how it is designed and why (start here to understand it)
├── skill/design-system-kit/SKILL.md   ← the agent skill: hard rules, procedure, fallback values
│
├── tokens/
│   ├── globals.css                    ← THE stylesheet: tokens, dark theme, Tailwind bridge, all it-* classes
│   ├── design-tokens.json             ← same tokens as data + the computed contrast table (generated)
│   ├── COLOR-PALETTE.md               ← roles, light/dark values, contrast table, known quirks
│   └── check-contrast.mjs             ← zero-dependency WCAG checker + token exporter
│
├── docs/
│   ├── COMPONENTS.md                  ← button, card, fields, badge, chips, list, table, empty/error/loading
│   ├── PAGE-PATTERNS.md               ← dashboard, list+filters, detail, form, sign-in, system pages
│   ├── LAYOUT-AND-SHELL.md            ← root layout, drawer, header, account menu, phone tab bar, print
│   ├── FEEDBACK-DIALOGS-TOASTS.md     ← useConfirm / useToast rules and behaviour
│   ├── TYPOGRAPHY-AND-ICONS.md        ← type scale, font loading, the Icon component
│   ├── ACCESSIBILITY.md               ← rules, known deviations, checklist, test contracts
│   ├── DARK-MODE-AND-THEMING.md       ← how the theme works + the re-skin recipe
│   └── BUILD-PLAYBOOK.md              ← phase-by-phase plan to apply this + verification
│
├── templates/
│   ├── layout.tsx                     ← root layout: fonts, pre-paint theme script, skip link, FeedbackProvider
│   └── DEPENDENCIES.md                ← packages/versions, file layout, "things to edit after copying"
│
└── reference-components/              ← working React source copied from the app (adapt, don't import)
    ├── ui/Icon.tsx
    ├── layout/NavigationChrome.tsx, PrimaryNav.tsx
    ├── feedback/FeedbackProvider.tsx, feedback-state.ts
    └── patterns/  StatusBadge, PriorityBadge, QuickFilters, DashboardView, NewProjectForm, login-page
```

## Quick start (new project, ~10 minutes)

1. Next.js (App Router) + TypeScript + Tailwind v4 (`templates/DEPENDENCIES.md`).
2. Copy `tokens/globals.css` → `src/app/globals.css`.
3. Copy `templates/layout.tsx` → `src/app/layout.tsx`; copy `reference-components/feedback/*` and `ui/Icon.tsx`.
4. Copy `layout/NavigationChrome.tsx`, write your nav list and icon map, change logo letters/name/storage prefix.
5. Build pages from `docs/PAGE-PATTERNS.md` using the `it-*` classes.
6. Verify: `node <kit>/tokens/check-contrast.mjs src/app/globals.css` → exit 0; then look at 1440/1024/768/390 px in
   light and dark.

## Re-skin for another brand

Edit the role **values** in `globals.css` (and the dark block), run `check-contrast.mjs`, fix what fails.
Do not edit components or rename roles. Full recipe: `docs/DARK-MODE-AND-THEMING.md`.

## Honest notes

* **Derived vs observed.** Colours, radii, classes and layouts are copied from the running app. The rules text
  (e.g. "one primary per region", "never nest cards") describes how the app is used consistently; the app has
  no automated lint for them.
* **Quirks kept on purpose**, documented in `tokens/COLOR-PALETTE.md`: `--brand-lime` is blue; the font variable
  is still named `--font-geist-sans` but holds Google Sans Flex.
* **Known contrast advisory:** light secondary-button outline vs its own fill = 1.32:1 (label is 12.57:1).
* `reference-components/patterns/*` import project modules; use them for structure and markup.
* No third-party kit assets were used; icons are inline SVG written for the app, fonts come from Google Fonts
  via `next/font` (check their licence for your use).
* This copy is the one VTU Report Studio follows.