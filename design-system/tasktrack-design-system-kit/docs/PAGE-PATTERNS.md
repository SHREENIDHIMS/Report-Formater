# Page patterns — how screens are composed

Worked examples live in `reference-components/patterns/`. These files import project-specific modules
(`@/server/...`, `../admin/send`); **copy the markup and structure, replace the data layer.**

## 1. Dashboard / home (`patterns/DashboardView.tsx`)

```
header (max-w-3xl space-y-2):  .it-kicker "Your workspace" · h1.it-page-title "Hello, Asha." · p.it-muted summary sentence
section "My work":             h2.it-section-title  +  grid gap-4 sm:grid-cols-2 xl:grid-cols-4  of <Stat/>
section "Awaiting your action" (staff only): same grid of <Stat/> + an it-card "Waiting longest…" list
section grid lg:grid-cols-2:   it-card "Upcoming deadlines" · it-card "Assessments and feedback"
```

* **Stat** = a link-card: `it-card flex flex-col gap-1 hover:bg-surface-2` → label (`it-muted text-sm
  font-medium`), value (`text-3xl font-semibold tracking-tight`, turns `text-warn` / `text-ok` only when
  there is something to act on and the tone says so), hint (`it-muted text-xs`). The whole card is the link
  (target ≥ 44 px).
* The summary sentence is **computed** from the numbers ("You have 2 overdue tasks and 1 waiting for
  review.") so the page answers "what needs attention?" in words.
* Lists inside cards use the divided list (`docs/COMPONENTS.md`). Each card ends with one `it-button
  it-button-secondary` (main follow-up) and optionally a `it-button-ghost` link.
* Role-aware: staff-only sections render only for staff; interns never see manager analytics.

## 2. List page with filters

```
header: kicker + title + sentence                      ← what this list is
quick filters: <nav aria-label="Quick filters"> chips  ← one-click common views (URL query driven)
filter form:   it-card with it-field-label fields + "Apply" (primary) / "Clear" (ghost)
results:       divided list or card list (it-card-soft rows on phone, table on desktop for dense admin data)
footer:        pagination or "Showing N of M" it-card-soft notice
```

* Filters are **GET forms / query strings** (shareable, back-button safe), never component-only state.
* Empty and filtered-empty states say what is missing and the next action.
* Cap long lists and say so ("Showing the latest 50 of 213 matching updates.").

## 3. Detail page

```
header it-card space-y-4:  kicker "Task detail" · h1.it-page-title (break-words) · project link (text-accent) ·
                           badge row (StatusBadge, PriorityBadge, Late badge)   [flex flex-wrap gap-2]
sections:                  it-card each: Details · Acceptance criteria · Activity timeline · Evidence · Comments · Actions
```

* Activity / history is a chronological list with author, local date-time (IST format) and the change.
* Destructive or irreversible actions (reopen, cancel, remove) sit in an "Actions" card and use
  `useConfirm()` (`tone: "danger"` for destructive).
* Show date-times like `13 Nov 2026, 17:26 IST`; use one explicit timezone (here `Asia/Kolkata`).

## 4. Form (`patterns/NewProjectForm.tsx`)

```
<form class="it-card space-y-4" aria-labelledby="new-project-title">
  <h2 id="new-project-title" class="it-section-title">New project</h2>
  <label class="it-field-label">Project name <input class="it-field" required minLength maxLength/></label>
  <label class="it-field-label">Short summary (optional) <textarea class="it-field" rows=3 maxLength=1000/></label>
  <div class="grid gap-4 sm:grid-cols-2"> two short fields (dates) </div>
  <p id="tags-help" class="it-muted text-sm">hint</p>
  <button class="it-button it-button-primary" disabled={busy || !valid}>{busy ? "Creating…" : "Create project"}</button>
  <p class="it-muted text-sm">What happens next.</p>
</form>
```

* Validate on the client (HTML attributes) **and** the server (the server is the authority). On failure:
  `toast.error(message)` and re-enable the button; field-level problems stay inline with `aria-invalid`.
* Optional fields are labelled "(optional)". Limits are enforced with `maxLength` that **matches the server
  contract** (change both together — e.g. summary 200 → 1000 touched the zod contract and both forms).
* After success navigate (`router.push`) and `router.refresh()`; or `toast.success("Saved.")` for in-place edits.

## 5. Sign-in / auth (`patterns/login-page.tsx`)

Centred `it-card` (max 420 px) with: logo tile (`size-12 rounded-2xl bg-brand-lime text-brand-lime-contrast`),
kicker, `it-page-title` "Sign in", one muted sentence, optional success notice
(`role="status" rounded-xl bg-ok-bg p-3 text-sm text-ok`), the form. Password field has a show/hide button
with `aria-pressed`. Never reveal whether the email exists.

## 6. System pages

* `loading.tsx`: `<p role="status" aria-live="polite" class="it-card text-muted">Loading…</p>`
* `not-found.tsx`: `it-card` + `it-page-title` "Page not found" + primary "Back to home".
* `error.tsx`: same card shape; say what happened in plain words and offer "Try again" (primary) and a way out.
* 403 screens use the same card; do not leak whether the resource exists.

## 7. Assessment / timed screens (specific to this product, reusable idea)

Autosave status is a **persistent inline indicator** ("Last saved 14:02"), not a toast. The timer announces
at sensible intervals (not every second) and respects accommodations. Question navigator = a row of
numbered buttons with `aria-current`. Grading uses a per-criterion rubric list with a marks input per line.

## 8. Role-aware information hierarchy (from the source product)

1. What needs attention today? 2. What can I do next? 3. What evidence/feedback explains the status?
4. How am I progressing over time? Do not overwhelm interns with manager analytics or peer comparisons.
