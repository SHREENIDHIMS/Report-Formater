# Components — anatomy, states and exact classes

Everything here exists in `tokens/globals.css` (the `it-*` layer) or in `reference-components/`.
Use these before inventing anything. Counts show how heavily each is used in the source app (so you know
what is the "house style"): `it-button` 185 · `it-field-label` 176 · `it-field` 168 · `it-card` 167 ·
`it-muted` 126 · `it-section-title` 97 · `it-badge` 55 · `it-page-title` 51 · `it-kicker` 38.

## Button — `.it-button` + one variant

```html
<button class="it-button it-button-primary">Create project</button>
<a class="it-button it-button-secondary" href="…">Open the review queue</a>
```

| Variant | Look | Use |
|---|---|---|
| `it-button-primary` | solid `primary`, `primary-contrast` label, hover opacity .87 | the **one** main action in a card/region; the selected filter chip |
| `it-button-secondary` | `secondary` fill + `secondary-border` outline + `secondary-contrast` label | second actions, un-selected filter chips |
| `it-button-ghost` | transparent, `text`; hover `surface-2` | tertiary links ("All my tasks") |
| `it-button-neutral` | `surface-2` fill; hover `border` | Cancel in a dialog |
| `it-button-danger` | solid `danger-solid` + `danger-solid-contrast` | destructive confirm only |

Base: inline-flex, centred, `min-height: 44px`, `gap: 8px`, **pill** (999 px), padding `10px 18px`, 14 px /
600. `:active` nudges down 1 px. `:disabled` = `opacity .5`, `cursor: not-allowed`. Busy buttons change the
label ("Creating…") and are `disabled`. `aria-current="page"` on a button/link-button adds a 2 px `on-tint`
inset ring and the tint fill (selected state that is not colour-only).

**Rules:** one primary per region; destructive actions use `danger` only inside the confirm dialog (or a
clearly red-labelled control); icon-only controls need an `aria-label`.

## Card — `.it-card` and `.it-card-soft`

* `.it-card`: `surface` + `1px solid border` + `radius 12px` + `padding 24px`. Compose layout with
  `space-y-2/3/4`, `flex`, `grid`. A **stat card** is an `it-card` that is also a link: add
  `flex flex-col gap-1 transition-colors hover:bg-surface-2 focus-visible:bg-surface-2`.
* `.it-card-soft`: `surface-2`, no border, same radius/padding — **notices, empty states, nested items,
  "showing N of M" hints**. Add `text-sm text-muted role="status"` (neutral) or `text-danger role="alert"`.
* Never put a shadow on a card. Never nest an `it-card` inside an `it-card` (use `it-card-soft` or a divider).

## Typography classes

| Class | Spec | Use |
|---|---|---|
| `.it-page-title` | `clamp(1.75rem, 2vw, 2.25rem)`, 1.15 line-height, 600, tracking −0.025em | one `<h1>` per page |
| `.it-section-title` | 1.25 rem, 1.35, 600, tracking −0.015em | `<h2>` of a section/card |
| `.it-kicker` | 0.72 rem, 700, tracking .12em, UPPERCASE, `accent` | small label above the page title ("Your workspace", "Task detail") |
| `.it-muted` | `color: muted` | supporting text. Never use opacity to mute text |
| stat value | `text-3xl font-semibold tracking-tight` | numbers on stat cards |
| caption | `text-xs it-muted` | hints under list rows |

## Fields — `.it-field` and `.it-field-label`

```html
<label class="it-field-label">Project name
  <input class="it-field" required minlength="2" maxlength="120" />
</label>
<label class="it-field-label">Description (optional)
  <textarea class="it-field" rows="4" maxlength="2000"></textarea>
</label>
<p id="tags-help" class="it-muted text-sm">Separate tags with commas. Up to 10.</p>
```

* `.it-field-label`: flex column, `gap 7px`, 14 px / 600 — the **visible label wraps the control** (no
  placeholder-as-label). Mark optional fields in the label text: "(optional)".
* `.it-field`: block, full width, `min-height 48px`, 1 px `input-border`, radius 8 px, `surface`, `text`,
  padding `10px 14px`, **16 px font**. `:disabled` opacity .6. `[aria-invalid="true"]` → `danger` border.
* A global rule also styles bare `input/select/textarea` (min-height 44, radius 8, `input-border`, 16 px;
  textarea min-height 100) so forgotten classes still look right. Checkboxes/radios are not styled.
* Layout: stack with `space-y-4`; pair short fields with `grid gap-4 sm:grid-cols-2`.
* Errors: **text** next to the field (`aria-invalid`, `aria-describedby`) — not colour alone. Server/action
  failures go to `toast.error(...)`; field validation stays inline.
* Hints: `<p id=… class="it-muted text-sm">` linked with `aria-describedby`.
* Textareas for free text (summaries, descriptions, answers) — not single-line inputs with a small
  `maxLength`.

## Badge — `.it-badge` + tone

```html
<span class="it-badge it-badge-ok"><span aria-hidden="true">✓</span>Verified complete</span>
```

Inline-flex, `gap 5px`, radius 8 px, padding `4px 9px`, 12 px / 600, no wrap. Tones: `ok` · `info` · `warn` ·
`danger` · `neutral`. **Always text + a glyph** (`aria-hidden`) + the tone.

Domain badge pattern (see `reference-components/patterns/StatusBadge.tsx`, `PriorityBadge.tsx`):

| Status | Tone | Glyph |
|---|---|---|
| Verified complete | ok | ✓ |
| Blocked | danger | ! |
| Submitted · Changes requested | warn | ↗ · ○ |
| In progress | info | ◐ |
| Not started / other | neutral | ○ |
| Priority Urgent · High · Medium · Low | danger · warn · info · neutral | ‼ · ↑ · • · ↓ |
| Due: overdue · today · later | danger · warn · neutral | (text "Overdue 2d", "Today") |

Write a `statusLabel()` helper (`VERIFIED_COMPLETE → "Verified complete"`) so the label text is derived
once. Recreate this pattern with the new project's enums.

## Filter chips (quick filters)

A `<nav aria-label="Quick filters" class="flex flex-wrap gap-2">` of links styled as buttons:
active = `it-button it-button-primary` + `aria-current="page"`; inactive = `it-button it-button-secondary`.
State lives in the URL query string (shareable, back-button safe). See `patterns/QuickFilters.tsx`.

## Dialog (confirm) and toast

Use `useConfirm()` / `useToast()` from `reference-components/feedback/`. Full spec:
`docs/FEEDBACK-DIALOGS-TOASTS.md`. Classes: `.it-dialog`, `.it-dialog-body` (32 px padding),
`.it-dialog-title`, `.it-dialog-message`, `.it-dialog-actions`; `.it-toast-region`, `.it-toast`,
`.it-toast-success|error|info`, `.it-toast-icon`, `.it-toast-text`, `.it-toast-close`.

## Divided list

```html
<ul class="divide-y divide-border" aria-label="Tasks">
  <li class="flex flex-wrap items-center justify-between gap-2 py-2.5">
    <div class="min-w-0"><a class="block truncate font-medium hover:underline">Title</a>
      <span class="it-muted text-xs">Project · Person</span></div>
    <span class="it-badge it-badge-warn">Today</span>
  </li>
</ul>
```

Primary line = link (`font-medium hover:underline`, truncate); secondary line = `it-muted text-xs`; the
status/due badge sits on the right; rows wrap on narrow screens.

## Table

Used for dense admin data (users, assignments, import preview, trend reports):
`<table class="w-full text-sm">`, `<caption class="sr-only">…</caption>`, `<th scope="col" class="p-3">`.
Below `md`, prefer a card list (`it-card-soft` rows) over a table that scrolls horizontally. Wrap a wide
table in `overflow-x-auto` with a labelled region only if a card list is not feasible.

## Empty / error / loading blocks

| State | Markup |
|---|---|
| Empty | `<p class="it-card-soft p-5 text-sm text-muted">No improvement goals yet.</p>` — say what is missing **and the next action** |
| Filtered empty | same, text "No goals match these filters." + a clear-filters link |
| Error | `<p class="it-card-soft p-5 text-sm text-danger" role="alert">These filters could not be applied. Clear them and try again.</p>` |
| Loading (route) | `<p role="status" aria-live="polite" class="it-card text-muted">Loading…</p>` (`app/loading.tsx`) |
| 404 | `it-card flex flex-col items-start gap-5` + `it-page-title` + primary "Back to home" |
| Truncation notice | `it-card-soft text-sm text-muted role="status"`: "Showing the latest N of M…" |

Every data view needs all four: loading, empty, error, populated.

## Navigation pieces

Drawer, header, account menu, phone tab bar: `docs/LAYOUT-AND-SHELL.md` and
`reference-components/layout/NavigationChrome.tsx`.

## Icons

`reference-components/ui/Icon.tsx`: `<Icon name="home" className="size-5" />`. Add a name = add one entry to
the `IconName` union and the `paths` map (24×24 viewBox, stroke 1.7, round caps/joins). Always
`aria-hidden`; the visible text (or `aria-label`) carries the meaning. See `docs/TYPOGRAPHY-AND-ICONS.md`.
