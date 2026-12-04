# Layout and shell

Source: `reference-components/layout/NavigationChrome.tsx`, `templates/layout.tsx`, `tokens/globals.css`.

## Breakpoints (Tailwind defaults)

| Width | Behaviour |
|---|---|
| `< 640` (phone) | no drawer; header row with logo + theme toggle + account menu; **floating bottom tab bar**; `px-4` page padding; cards stack; stat grid 1 column |
| `640–1023` (tablet) | same as phone but `sm:px-6`; stat grid 2 columns |
| `≥ 1024` (`lg`, desktop) | **docked left drawer** appears, content gets left padding; stat grid up to 4 columns (`xl`) |

Design and test at **1440 / 1024 / 768 / 390 px**, light and dark. No horizontal page scroll at 390.

## Root structure (`templates/layout.tsx`)

```
<html lang="en-GB" class="{font vars} h-full antialiased" suppressHydrationWarning>
  <head><script>…pre-paint theme + rail state…</script></head>
  <body class="min-h-full">
    <a href="#main" class="sr-only focus:not-sr-only …">Skip to content</a>      ← first focusable thing
    <FeedbackProvider>                                                          ← dialog + toasts
      <div class="app-content min-h-screen">                                     ← gets the drawer offset
        <Suspense><PrimaryNav/></Suspense>                                       ← drawer + header + tab bar
        <main id="main" class="mx-auto w-full max-w-[100rem] px-4 pb-28 pt-7 sm:px-6 lg:pb-12 lg:pr-12 lg:pt-8">
          {children}
        </main>
      </div>
    </FeedbackProvider>
  </body>
</html>
```

* `<main>`: max width **100 rem**, `px-4 sm:px-6`, `lg:pr-12`, top padding 28 → 32 px, **bottom padding 112 px
  (`pb-28`) on phones so the tab bar never covers content**, 48 px on desktop.
* Pre-paint script (inline, in `<head>`): reads `localStorage["<prefix>-theme"]`, falls back to
  `prefers-color-scheme`, sets `document.documentElement.dataset.theme`; also sets `dataset.rail` from
  `localStorage["<prefix>-rail"]`. Wrapped in `try/catch` — storage can throw in private mode.
* `suppressHydrationWarning` on `<html>` because the script changes attributes before React hydrates.

## Desktop drawer (`.desktop-rail`)

* `fixed inset-y-0 left-0 z-30 hidden lg:flex flex-col border-r border-border bg-surface`, width
  **256 px open / 72 px collapsed**. It is flush with the viewport edge (not floating).
* Top: logo row `h-16 border-b border-border px-4` — logo tile `size-10 rounded-control bg-primary
  text-primary-contrast` with 2 letters, product name (`font-semibold`, `sr-only` when collapsed).
* Middle: `<nav aria-label="Primary">` scrollable, groups (`role="group" aria-label="Work"`), group heading
  `text-xs font-semibold uppercase tracking-wide text-muted` (`sr-only` when collapsed), items
  `min-h-14 rounded-full px-4 text-sm font-semibold`, icon `size-5`.
  Active item: `bg-tint text-on-tint` + `aria-current="page"`. Inactive: `text-text hover:bg-surface-2`.
  Collapsed: labels become `sr-only`; each link keeps a `title` tooltip.
* Bottom: collapse/expand button (`aria-expanded`, `aria-label` "Collapse navigation"/"Expand navigation")
  with a chevron that rotates 180°.
* Unread bubble (e.g. Inbox): `absolute -right-1.5 -top-1.5 rounded-full bg-danger-bg text-danger text-[10px]
  font-bold`, `aria-hidden`; the link text also says "(3 unread)" for screen readers; cap at "99+".
* **Content offset rule (do not forget):** in `globals.css`
  ```css
  @media (min-width: 1024px) {
    body:has(.desktop-rail) .app-content { padding-left: 256px; transition: padding-left 200ms ease; }
    html[data-rail="closed"] body:has(.desktop-rail) .app-content { padding-left: 72px; }
  }
  ```
  Without it the fixed drawer covers the page. The drawer **pushes** content; it never overlays it.
* Not signed in → no drawer; header shows a primary "Sign in" button.

## Header row

`<header class="relative z-20 mx-auto flex w-full max-w-[100rem] items-center gap-3 px-4 pb-2 pt-5 sm:px-6
lg:pr-12 lg:pt-10">`. Left: logo link (`lg:hidden`, brand tile + name). Right (`ml-auto`): theme toggle and the
account menu.

* **Theme toggle:** `grid size-11 place-items-center rounded-full bg-surface hover:bg-surface-2`,
  `aria-label="Toggle color theme"`, moon icon in light (`dark:hidden`), sun icon in dark (`hidden dark:block`).
* **Account menu:** native `<details>`/`<summary>` (no JS menu library): pill `min-h-11 rounded-full bg-surface`
  with initials avatar (`size-8 rounded-full bg-ok-bg text-ok`), truncated name (hidden under `sm`),
  chevron. Panel: `absolute right-0 mt-2 w-56 rounded-card bg-surface p-3 shadow-popup`: "Signed in as …",
  the nav items that do not fit the phone tab bar, "Profile and password", Sign out. Each item
  `min-h-11 rounded-control px-3 text-sm hover:bg-surface-2`.

## Phone tab bar

`<nav aria-label="Primary mobile" class="fixed inset-x-3 bottom-3 z-30 rounded-card bg-surface p-1.5
shadow-popup lg:hidden">` with a 4-column grid: Home, Tasks, Assessments, Reviews (choose the 4 most-used
sections; everything else goes in the account menu). Item: `min-h-14 flex-col items-center justify-center
gap-1 rounded-[22px] text-[11px] font-semibold`; active `bg-tint text-on-tint` + `aria-current="page"`,
inactive `text-muted hover:bg-surface-2`. Toasts sit above it (`.it-toast-region` bottom 88 px under 1024).

## Page anatomy

```
<main>
  <header class="max-w-3xl space-y-2">   kicker · it-page-title · it-muted sentence   </header>
  <section aria-labelledby="x" class="space-y-3">  it-section-title + grid of cards/lists  </section>
  …
</main>
```

* Vertical rhythm between sections: `space-y-8`. Inside a section: `space-y-3`. Card grid gap: `gap-4`.
* Two-column areas: `grid gap-4 lg:grid-cols-2`. Stat row: `grid gap-4 sm:grid-cols-2 xl:grid-cols-4`.
* One `<h1>` per page; sections are `<section aria-labelledby>`; headings never skip levels.
* Centred narrow page (sign-in): `mx-auto flex min-h-[65vh] max-w-[420px] items-center` + `it-card w-full
  space-y-8 p-8 sm:p-10` (see `patterns/login-page.tsx`).

## Print

`@media print` hides the drawer, header and nav, removes the content offset, and `.print-paper` renders black
on white with cards that do not break across pages. Use `.print-paper` on printable pages (assessment paper,
review report).

## Storage keys

Theme: `interntrack-theme` (`"light" | "dark"`). Drawer: `interntrack-rail` (`"open" | "closed"`, custom event
of the same name keeps components in sync via `useSyncExternalStore`). **Rename the prefix per project** in
`layout.tsx`'s script and `NavigationChrome.tsx`.
