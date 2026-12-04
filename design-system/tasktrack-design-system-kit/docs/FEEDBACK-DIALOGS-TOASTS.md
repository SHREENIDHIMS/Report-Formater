# Feedback: confirmations and toasts

Source: `reference-components/feedback/FeedbackProvider.tsx` and `feedback-state.ts` (pure logic, unit-testable).
Mount `<FeedbackProvider>` **once** in the root layout, wrapping the app.

## Rule: never use the browser's `alert`, `confirm` or `prompt`

They block the page, cannot be styled, and break browser automation. Use these instead.

## Confirmation card — `useConfirm()`

```tsx
const confirm = useConfirm();
if (!(await confirm({ title: "Remove question 3?", message: "This cannot be undone.",
                      confirmLabel: "Remove", tone: "danger" }))) return;
```

* Renders one designed card in a native `<dialog>` opened with `showModal()`: focus is trapped, **Escape or a
  click outside cancels**, focus returns to the control that opened it. Resolves `true` (confirm) or `false`.
* A second question while one is open cancels the first.
* `tone: "danger"` = red action button **and** autofocus on Cancel (safe default); default tone = blue action
  button focused. Use `danger` for removing, cancelling, ending, deleting.
* Defaults: `confirmLabel "Confirm"`, `cancelLabel "Cancel"`. Write specific labels ("Remove", "Publish").
* Card styling (`.it-dialog*`): width `min(28rem, 100vw − 2rem)`, radius 24 px, shadow `popup`, body padding
  32 px, title 20 px/600, message `muted` 1.55 line height, actions row `gap 12px` (Cancel = neutral button,
  action = primary or danger). Backdrop `rgb(17 24 39 / .55)`. Enter animation 160 ms (disabled under
  reduced motion).
* Without a provider (unit test / story) `useConfirm` falls back to `window.confirm` so it never crashes.

## Toasts — `useToast()`

```tsx
const toast = useToast();
toast.success("Saved.");
toast.error(err instanceof Error ? err.message : "Could not save");
toast.info("Imported 12 rows.");
```

| Kind | Auto-dismiss | Role | Look |
|---|---|---|---|
| success | 5 s | `status` | `✓` in an `ok-bg`/`ok` circle |
| info | 6 s | `status` | `i` in an `info-bg`/`info` circle |
| error | **stays until dismissed** | `alert` | `danger` border, `!` in a `danger-bg`/`danger` circle |

* Queue rules (`feedback-state.ts`): max **4** visible (oldest drops first); an identical message already
  showing is refreshed, not stacked. Hover or keyboard focus **pauses** the auto-dismiss timer.
* Position: fixed bottom-right (`right 16px, bottom 16px`, width `min(24rem, 100vw − 2rem)`), **bottom 88 px
  under 1024 px** so it clears the phone tab bar. Region is `role="region" aria-label="Notifications"`.
* Each toast has a dismiss button (`aria-label="Dismiss notification"`).

## What stays inline (do NOT turn into toasts)

Field-level validation (sign-in, set-password, task action fields), edit-conflict messages that carry a
Refresh button, server-rendered page notices, persistent indicators (autosave "Last saved", the timer,
marks progress) and empty states. Inline = next to the thing it describes, with text (not colour alone).

## Tests

`feedback-state.ts` has no React or DOM; test the reducer directly (max 4, duplicate refresh, dismiss).
Browser flows test the card by role (`dialog`) and name, never by CSS class.
