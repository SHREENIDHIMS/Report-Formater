# Dependencies and file layout

## Versions in the source project (read from its `package.json`)

| Package | Version |
|---|---|
| next | 16.4.5 |
| react / react-dom | 19.3.0 |
| tailwindcss | ^4 (v4 is required — the tokens use `@theme inline` and `@custom-variant`) |
| @tailwindcss/turbopack | ^4 (the source project's Tailwind integration; there is **no** `postcss.config`) |
| typescript | ^5 |
| vitest | ^2.1.9 |
| @playwright/test | 1.64.1 |
| zod | 4.6.7 (validation; the forms' `maxLength` must match the zod contract) |

For a **new** project the standard Tailwind v4 + Next setup also works (`npm i -D tailwindcss @tailwindcss/postcss`
and a `postcss.config.mjs` with `{ plugins: { "@tailwindcss/postcss": {} } }`). That path was **not verified
in the source project** — it is the documented Tailwind route; check it builds.

```bash
npm i next react react-dom
npm i -D tailwindcss @tailwindcss/postcss typescript @types/react @types/node
# optional QA
npm i -D vitest @playwright/test @axe-core/playwright
```

No UI-kit package (shadcn / MUI / Radix), no icon package, no chart package.

## Files to create in the target project

```
src/app/globals.css                          ← tokens/globals.css (verbatim)
src/app/layout.tsx                           ← templates/layout.tsx (edit title, storage prefix, nav import)
src/components/ui/Icon.tsx                   ← reference-components/ui/Icon.tsx
src/components/feedback/FeedbackProvider.tsx ← reference-components/feedback/*
src/components/feedback/feedback-state.ts
src/components/NavigationChrome.tsx          ← reference-components/layout/NavigationChrome.tsx
src/components/PrimaryNav.tsx                ← reference-components/layout/PrimaryNav.tsx (rewrite the data calls)
src/app/loading.tsx, not-found.tsx, error.tsx← see docs/PAGE-PATTERNS.md §6
```

## Things to edit after copying

* `NavigationChrome.tsx`: imports `NAV_GROUPS` / `NavItem` from `@/server/auth/nav` — provide your own nav
  list (`{ href, label, group }[]` + group order). The `icons` map (href → icon name) is product-specific;
  `primaryMobile` picks the 4 hrefs that sit in the phone tab bar; the Inbox unread bubble is optional.
* `PrimaryNav.tsx`: calls `getSessionUser`, `navFor(roles)`, `unreadCount` — replace with your auth/data.
* Logo letters "IT" and the name "TaskTrack"; `lang="en-GB"`; `metadata`.
* Storage keys `interntrack-theme`, `interntrack-rail` (in `layout.tsx` and `NavigationChrome.tsx`).
* `SignOutButton` (not included) — a form/button that signs the user out.
* `@/` import alias must resolve to `src/` (tsconfig `paths`).
* `patterns/*` files import project modules (`../admin/send`, `@/server/...`): copy structure and markup only.
