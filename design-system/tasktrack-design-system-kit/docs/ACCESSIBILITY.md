# Accessibility — part of the design, not a pass at the end

Target: **WCAG 2.2 AA**. The contrast part is mechanical (`tokens/check-contrast.mjs`); the rest is the
checklist below.

## Hard rules

1. **Status = text + glyph + colour.** Never colour alone (badges, due dates, charts, validation).
2. Contrast: text ≥ 4.5:1, non-text UI (focus ring, input border, selected mark) ≥ 3:1 — in **both** themes.
   Muted text is the solid `--muted` colour, never opacity.
3. Visible focus: `:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px }`. Never remove it.
4. Keyboard: everything reachable and operable; Escape closes dialogs; first focusable element is the
   **Skip to content** link; focus returns to the opener after a dialog.
5. Targets ≥ 44×44 px on touch (buttons `min-height 44`, nav items 56, header buttons `size-11`).
6. Inputs: visible labels wrapping the control, ≥ 44 px high, **16 px font** (prevents iOS zoom); errors in
   text with `aria-invalid` + `aria-describedby`; hints linked the same way.
7. Semantics: landmarks (`header`, `nav aria-label`, `main#main`), one `<h1>`, ordered headings, lists as
   `<ul>`, tables with `<caption class="sr-only">` and `<th scope="col">`, `aria-current="page"` on the
   current nav item/filter chip.
8. Live regions: toasts (`status` / `alert`), loading (`role="status" aria-live="polite"`), autosave
   confirmation polite. No high-frequency announcements (timers announce at sensible intervals).
9. Motion: `prefers-reduced-motion` removes all animation/transition (already in `globals.css`).
10. Responsive: no horizontal page scroll at 390 px; tables become card lists on phones; no hover-only or
    drag-only interactions.
11. Never use `window.alert/confirm/prompt` (`docs/FEEDBACK-DIALOGS-TOASTS.md`).
12. Dates and times: one explicit timezone, written unambiguously ("Fri 6 Nov 2026, 3:00 PM IST").
13. Keep accessible names and roles **stable** when restyling; if one must change, update its test in the
    same commit.
14. Any new colour = a role pair in **both** themes + a line in `check-contrast.mjs`.

## Collapsed drawer and unread counts

When the drawer is collapsed, labels become `sr-only` (still read), each link keeps a `title`. The unread
bubble is `aria-hidden`; the link's text says "(3 unread)".

## Known deviations (recorded, not hidden)

* Light mode: secondary-button **outline** vs its own fill = 1.32:1 (advisory in the script). The label is
  12.57:1 and the button is identified by label + fill; outline is decorative. Darken `--secondary-border`
  in light mode if the outline must itself be a perceivable boundary.
* The lowest hard-pass pair is the light input border on white (4.53:1) — comfortable but do not lighten it.

## Checklist before saying "done"

- [ ] `node tokens/check-contrast.mjs src/app/globals.css` exits 0 (report the counts)
- [ ] Tab through the page: order is logical, focus ring visible, skip link works
- [ ] Every data view has loading, empty, error and populated states
- [ ] Forms: labels, required/optional text, error text, busy state
- [ ] Light and dark both checked; dark focus ring and borders visible
- [ ] 1440 / 1024 / 768 / 390 px checked; no horizontal scroll at 390; phone tab bar does not cover content
- [ ] Screen-reader names for icon-only controls, badges, nav groups, unread counts
- [ ] Reduced motion honoured
- [ ] Optional: `@axe-core/playwright` on key pages (zero serious/critical)

## Test contracts to keep

Tests find things by **role and accessible name** (`getByRole("button", { name: "Create project" })`,
`getByRole("dialog")`, `getByRole("navigation", { name: "Primary" })`), not by CSS classes. Restyling must not
break them.
