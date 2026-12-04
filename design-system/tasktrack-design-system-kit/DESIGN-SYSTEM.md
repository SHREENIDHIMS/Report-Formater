# The TaskTrack design system — how it is designed

This is the master explanation. Detail lives in `docs/`; the single source of truth for every value is
`tokens/globals.css`.

## 1. Idea in one paragraph

**Clear, calm, work-first.** A very pale blue-grey canvas (`#f8fafd`) holds white, bordered cards with a modest
12 px radius. Navigation is a docked left drawer (256 px open, 72 px collapsed) on desktop and a floating
bottom tab bar on phones. There is **one brand colour — Google-style blue** (`#0b57d0`): solid blue means "the
main action", a pale blue **tint** means "you are here / selected". Everything else is neutral grey. Four
quiet status hues (green, grey-blue, amber, red) are *supplemental* — every status also carries a word and a
glyph. Shadow appears only on things that float (menus, dialogs, toasts, the phone tab bar).

It was built for an internal task, assessment and review platform, so it favours **scannable lists, clear
status, big touch targets and honest empty/error states** over decoration.

## 2. Principles and what they mean in practice

| Principle | In practice |
|---|---|
| What needs attention today? | Pages open with a kicker + title + one plain sentence, then the numbers that need action (stat cards), then lists |
| One blue, used with meaning | Solid `primary` = the main action; `tint` = selected/current; `accent` = links and kickers. Never a second brand hue |
| Colour is never the only signal | Every badge = text **and** a glyph (`✓ ! ◐ ↗ ○ ‼ ↑ ↓`) **and** a tone colour |
| Cards are bordered, flat | `.it-card` = surface + 1 px border + 12 px radius + 24 px padding. No shadow |
| Shadow only for floating | `--shadow-popup` on drawer menu, dialog, toast, phone tab bar — nothing else |
| Large, calm controls | Buttons are full pills, min 44 px; inputs min 44–48 px and 16 px font (no iOS zoom) |
| Never a browser pop-up | Confirmations are one designed `<dialog>` card; results are toasts (see `docs/FEEDBACK-DIALOGS-TOASTS.md`) |
| Same behaviour, new skin | Restyling never renames an accessible name/role — tests keep passing |

## 3. Technology choices

| Concern | Choice | Why |
|---|---|---|
| Framework | Next.js 16 App Router, React 19, TypeScript | server components render pages; client components only where interaction needs it |
| Styling | **Tailwind CSS v4** + a small hand-written `it-*` component layer in `globals.css` | tokens as CSS variables bridged to Tailwind through `@theme inline`; the repeated things (button, card, field, badge) are one class, not 12 utilities |
| Dark mode | `data-theme="dark"` on `<html>` + `@custom-variant dark` + pre-paint script | explicit user toggle beats OS-only; script prevents a flash |
| Font | **Google Sans Flex** (`next/font/google`, variable `--font-geist-sans`) + Geist Mono (`--font-geist-mono`) | self-hosted by Next at build time; no runtime third-party request |
| Icons | One tiny in-repo `Icon` component (13 inline SVG paths, stroke 1.7, `currentColor`) | no icon dependency; always `aria-hidden` |
| Feedback | `FeedbackProvider` (native `<dialog>` confirm + toast queue) | one place for "are you sure?" and "it worked/failed" |
| Tests | Vitest (token/contrast, pure logic), Playwright (browser flows) | tokens and a11y are checked mechanically |

No UI-kit dependency (no shadcn / MUI / Radix).

## 4. How tokens flow

```
:root { --surface: #fff; … }                    ← plain CSS variables (light)
[data-theme="dark"] { --surface: #1f2023; … }   ← override only the values
@theme inline { --color-surface: var(--surface); … --radius-card: 12px; … }   ← Tailwind bridge
        ↓
class="bg-surface text-muted rounded-card shadow-popup"      ← Tailwind utilities for layout/one-offs
class="it-card it-button it-button-primary it-field it-badge-ok"   ← it-* classes for the repeated components
```

* Components **never contain a hex value** (the one place hex-like colours appear is the dialog backdrop
  `rgb(17 24 39 / .55)`). Use role names.
* Re-skinning = change values in `globals.css`, run `check-contrast.mjs`. Adding a role = one CSS var in
  `:root`, one override in `[data-theme="dark"]`, one `--color-*` line in `@theme inline`, one line in the
  contrast script.
* Generated Tailwind utilities: `bg|text|border-{bg,surface,surface-2,border,text,muted,primary,primary-contrast,secondary,secondary-contrast,tint,on-tint,brand-lime,brand-lime-contrast,danger,danger-bg,warn,warn-bg,ok,ok-bg,info,info-bg,neutral-bg,accent,accent-data,focus,input-border,chart-bar,chart-bar-active}`,
  `rounded-{card,chip,control}`, `shadow-popup`, `font-sans`.

## 5. Shape, depth, spacing, motion

| Token | Value | Used by |
|---|---|---|
| `rounded-card` / `.it-card` | 12 px | cards, account menu, mobile tab bar |
| `rounded-control` | 8 px | inputs, selects, textareas, menu items, drawer logo tile |
| `rounded-chip` / `.it-badge` | 8 px | status badges |
| `rounded-full` / 999 px | pill | buttons, nav items, header buttons, avatars, unread bubble |
| dialog 24 px · toast 16 px · login mark `rounded-2xl` | | confirmation card, toast, sign-in logo tile |
| `shadow-popup` | `0 8px 10px -6px rgb(31 31 31/.10), 0 20px 25px -5px rgb(31 31 31/.12)` (dark: black 50 %) | menu, dialog, toast, tab bar |
| Spacing | Tailwind 4 px scale; used: `gap-2/3/4`, `space-y-2/3/4/8`, card padding 24, dialog 32, `py-2.5` list rows | |
| Motion | 160–200 ms ease (button 180, dialog/toast pop 160, drawer padding 200); **all animation and transition removed** under `prefers-reduced-motion` | |
| Focus | 2 px `--focus` outline, 2 px offset, on every `:focus-visible` | |

## 6. Components in brief

`it-button` (+ primary · secondary · ghost · neutral · danger) · `it-card` / `it-card-soft` · `it-page-title` ·
`it-section-title` · `it-kicker` · `it-muted` · `it-field` + `it-field-label` · `it-badge` (+ ok · info · warn ·
danger · neutral) · `it-dialog*` · `it-toast*` · drawer · phone tab bar · account menu · stat card · divided
list · filter chips · table · empty / error / loading blocks. Anatomy and exact classes: `docs/COMPONENTS.md`;
how pages are composed from them: `docs/PAGE-PATTERNS.md`.

## 7. What to change per project / what never to change

| Change per project | Keep |
|---|---|
| Palette role *values*, product name and logo letters, nav list and icons, storage-key prefix, copy, font family | Role names, the `it-*` class names, radii, shadow rule, spacing, component anatomy, a11y rules, `data-theme` mechanism, the `.app-content` offset rule |
