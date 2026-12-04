# Typography and icons

## Fonts (`templates/layout.tsx`)

```tsx
import { Geist_Mono, Google_Sans_Flex } from "next/font/google";
const googleSans = Google_Sans_Flex({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono  = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });
<html className={`${googleSans.variable} ${geistMono.variable} h-full antialiased`}>
```

* `next/font/google` downloads and self-hosts the fonts at build time — no runtime request to Google.
* The CSS variable is still named `--font-geist-sans` (historical) but **holds Google Sans Flex**.
  `--font-sans` in `@theme inline` = `var(--font-geist-sans), ui-sans-serif, system-ui, -apple-system,
  "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`, and `body` sets the same stack.
* To use another family: swap the import and keep the variable name (or rename it in `globals.css` and the
  layout together). Keep a system fallback stack.
* Monospace (`--font-geist-mono`) is for code/IDs only.

## Scale

| Use | Size / weight | How |
|---|---|---|
| Page title (h1) | clamp(28 px, 2vw, 36 px) / 600, −0.025em | `.it-page-title` |
| Section / card title (h2) | 20 px / 600, −0.015em | `.it-section-title` |
| Dialog title | 20 px / 600 | `.it-dialog-title` |
| Stat value | 30 px (`text-3xl`) / 600, tight | utility classes |
| Body | 16 px (inputs 16 px so iOS does not zoom) | default |
| Table / list text, field labels, buttons | 14 px (`text-sm`) / 600 for labels and buttons | |
| Badge, kicker, hints, captions | 12 px (`text-xs`, badge `.75rem`/600; kicker `.72rem`/700 uppercase +.12em) | |
| Drawer group heading | 12 px / 600 uppercase `tracking-wide` `text-muted` | |
| Phone tab label | 11 px / 600 | |

Rules: weights used are 500, 600, 700 only (kicker 700, headings and buttons 600, link rows `font-medium`).
Numbers in tables/stat cards may use `tabular-nums`. Muted text uses `text-muted`/`.it-muted` — never opacity.
Long titles use `break-words`; list titles `truncate`. Body line-height ≈ 1.5; dialog message 1.55.

## Icons (`reference-components/ui/Icon.tsx`)

* A single component with an `IconName` union and a `paths` map of inline SVG shapes — **no icon library**.
* Defaults: `viewBox="0 0 24 24"`, `fill="none"`, `stroke="currentColor"`, `strokeWidth="1.7"`, round caps and
  joins, **`aria-hidden="true"`**. Size with Tailwind (`size-5` = 20 px in nav, `size-4` in menus).
* Current names: `home` `tasks` `projects` `checkins` `assessment` `reviews` `queue` `admin` `sun` `moon`
  `menu` `chevron` `logout`.
* Add an icon: add the name to the union and a path to the map (24-grid, 1.7 stroke, no fills). Reuse names for
  related sections (the app maps `/goals → tasks`, `/learning → assessment`).
* Icon-only buttons get `aria-label`; icons next to text are decorative.
* Status glyphs inside badges are **text characters** (`✓ ! ◐ ↗ ○ ‼ ↑ ↓ •`), `aria-hidden`, not SVG.
* If a project needs many more icons, `lucide-react` (ISC licence) is the drop-in with the same 24 px /
  1.5–1.75 stroke look — keep the same sizes.
