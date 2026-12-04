# Build playbook — apply the system to a project

Work in phases, one coherent change per commit. **Do not change behaviour while restyling.**

| # | Phase | Do | Done when |
|---|---|---|---|
| 1 | Tokens | Copy `tokens/globals.css` → `src/app/globals.css`; adjust role **values** only if the brand differs | `node tokens/check-contrast.mjs src/app/globals.css` exits 0 |
| 2 | Root layout | Use `templates/layout.tsx` (font vars, pre-paint theme script, skip link, `FeedbackProvider`, `<main id="main">`) | Theme toggles without a flash; skip link works |
| 3 | Primitives | Copy `reference-components/ui/Icon.tsx`, `feedback/*`; recreate domain badges from `patterns/StatusBadge.tsx` with the project's enums | Confirm card + toasts work; badges show text + glyph |
| 4 | Shell | Copy `layout/NavigationChrome.tsx`; write the project's nav list (href, label, group, roles) and the icon map; swap logo letters, name, storage prefix | Drawer 256/72, phone tab bar, account menu, content offset rule all work |
| 5 | Home | Compose per `docs/PAGE-PATTERNS.md` §1 (kicker, title, sentence, stat cards, lists) | Answers "what needs attention?" in words |
| 6 | Lists/detail | Filter chips + results, detail header + sections, forms per §2–4 | Every view has loading / empty / error / populated |
| 7 | Auth/system | Sign-in card, 404, error, loading | Plain-words messages, one way out |
| 8 | Dark + a11y pass | Walk `docs/ACCESSIBILITY.md` checklist in both themes | All boxes ticked or deviation written down |

## Existing app (restyle)

Do phases 1, 2, 3 first, then migrate screens one at a time, replacing ad-hoc classes with `it-*`. Keep
accessible names. Run the project's tests after each screen.

## Verification (run it; report numbers)

1. `node tokens/check-contrast.mjs src/app/globals.css` — report pass count + exit code.
2. Project checks: lint, type-check (`tsc --noEmit`), unit tests, build.
3. Visual QA at **1440 / 1024 / 768 / 390 px** × light/dark: Chrome MCP (`resize_window`, new tab, toggle theme
   with the header button, read console) or Playwright screenshots. No horizontal scroll at 390.
4. Optional `@axe-core/playwright` on the key pages.

State in your report: which phase/files changed, the contrast result, the widths/themes you actually looked
at, anything you **derived** rather than copied, and any accessible-name changes. Do not say "done" while a
state (loading / empty / error / dark / 390 px) is unchecked.

## Exclude the kit from tooling

If the kit folder lives inside the repo, add it to ESLint/Prettier/tsc `exclude`/ignore lists (the
`reference-components/` files import `@/server/...` modules that do not exist in the new project). Best:
keep the kit **outside** the repo and point agents to its path.
