# Contributor handoff — current state and what is left

Last updated: 2026-12-05. Ticket definitions and acceptance criteria are in
[13-roadmap-and-backlog.md](13-roadmap-and-backlog.md). Read [`AGENTS.md`](../AGENTS.md) first.

## 1. What works today

A student can create a project, choose a template, upload a `.docx`, and see the saved original
(version 1, pinned to the chosen template version). A separate import worker claims the queued job,
parses the package, and stores a feature inventory, support counts and warnings on the version. The
report screen polls the job while it is queued or running, then shows that inventory, its support
levels and warnings. Templates can be listed and inspected through the public read-only registry API.
A Document IR library maps the supported imported structures to a stable schema with provenance. Nothing
formats, validates or exports a document yet, and the UI says so.

| Ticket | State |
|---|---|
| DOC-001 DOCX import spike | Done (parser and package validation in `apps/api/app/document_engine/importing`) |
| DOC-002 DOCX to PDF render spike | Done as a spike (`apps/api/app/rendering`, `apps/api/worker/rendering`) |
| DOC-003 Document inventory worker | Done: DB-backed claim/retry, stored import profile, `python -m app.worker.imports`, read endpoint |
| DOC-004 Document IR v1 | Done as a library: schema, deterministic import mapping, provenance and limitations. No API or UI uses it yet |
| VAL-001 Rule validator v1 | Done as a library; no API or UI uses it yet |
| DB-001 Core schema and migrations | Done |
| AUTH-001 Authentication adapter | **Backend only**: token verification. No sign-in UI, not tried against a real provider |
| PROJ-001 Project workspace | Done |
| UPLOAD-001 Safe upload service | Done, with the gaps in section 3 |
| TPL-001 Template registry | Done: package loader, trust gates, read-only public endpoints, `python -m app.scripts.sync_templates`. No admin write path |
| WEB-003 Mode and template picker | Done: mode selection, template list filtered by project scope, applicability confirmation, chosen version pinned to version 1. Manual mode stays disabled until EDIT-001 |
| WEB-004 Import review | Done: polls queued/running jobs, then shows totals, support counts, feature groups, warnings and package checks. Inventory only, not a score or approval |
| WEB-DS-001 Design system in the web app | Built and its checks pass. `feature_list.json` still says `in_progress`: `hx verify` blocks on local untracked files outside its scope |

## 2. What is left to build

Suggested order. Each item depends on the ones before it unless noted.

| # | Ticket | What is missing |
|---|---|---|
| 1 | FMT-001 Formatting plan | Deterministic dry run of template rules |
| 2 | FMT-002 DOCX transformation | New immutable version, change report, restore |
| 3 | RENDER-001 Render and page inspection | Turn the DOC-002 spike into an isolated job with page checks and thumbnails |
| 4 | WEB-005 / WEB-006 | Before/after preview; validation findings and navigation (expose VAL-001 through the API) |
| 5 | EDIT-001 / EDIT-002 | Structured manual editor and hybrid editing. Manual mode is disabled in the UI today |
| 6 | EXP-001 Export bundle | Final DOCX + PDF + manifest |
| 7 | PAY-001 to PAY-003 | Price catalogue, sandbox checkout, webhooks, server-side export entitlement |
| 8 | OPS-001, LEGAL-001, PILOT-001 | Deployment, observability, policies, student pilot |

Independent work that can start now: **WEB-001** (pricing placeholder, FAQ, login page — the sign-in
pattern is in the design kit), **WEB-002** (recent reports and job status on the dashboard; needs a
cross-project endpoint), and the sign-in half of **AUTH-001** (needs a Clerk account or another
provider; tokens must carry an `email` claim).

**DISC-001 is still open and blocks any "verified" template:** confirm the VTU scheme, student batch,
branches and the official guideline or college circular, with source links and the date checked.
`templates/vtu/be-btech-project-report/rules.yaml` stays `research-draft` until then. UX-001
(moderated student test) is also not done.

## 3. Must fix before real students use uploads

- The chosen template version is recorded and pinned, but no formatting is applied yet (FMT-001/FMT-002).
  The upload and success screens say this explicitly.
- The import worker is a polling process, not a supervised deployment. Run it with `make api-worker`
  (or `python -m app.worker.imports loop`). It must share `LOCAL_STORAGE_PATH` and `DATABASE_URL` with the
  API. Only local storage is implemented. Parsing runs in that process, not in a separately constrained
  container; add memory/CPU limits before untrusted production traffic.
- A parse failure stores the profile and fails the job honestly; the review screen shows the stored
  profile and the safe explanation. The inventory is not a validation result or an approval.
- Job progress is polled by the report screen every 3 seconds while a job is queued or running. It is
  not push, and closing the page stops the polling; the worker keeps running independently.
- The Document IR (DOC-004) represents paragraphs, headings, lists, tables and images only. Empty
  paragraphs, nested tables, floating-image placement, equations, fields, tracked changes and other
  unsupported constructs are preserved in the original but are not editable through the IR; the mapper
  lists them in `limitations`. No formatter or editor consumes the IR yet.
- No real malware scanner. Uploads are refused outside development until one is configured.
- Upload safety checks run in an API-process thread, not an isolated worker.
- No rate limits or storage quotas; abandoned uploads and deleted data are not purged.
- No audit events. Storage is local disk only (no private S3-compatible adapter).
- A database connection is held during file transfer.
- `mypy` ignores errors in `app.document_engine.*` and `app.rendering.*`.
- Not tested: screen reader pass, full keyboard pass, real file chooser and drag-and-drop, cancelling
  an upload in the browser, files near the 50 MB limit.

## 4. Front-end rules: use the design system

All UI follows the kit in [`design-system/tasktrack-design-system-kit/`](../design-system/tasktrack-design-system-kit/README.md).
Read `skill/design-system-kit/SKILL.md`, then `DESIGN-SYSTEM.md`.

- `apps/web/app/globals.css` is a copy of the kit's `tokens/globals.css`. Use role utilities and
  `it-*` classes; no hex colours in components.
- Shared pieces: `src/components/ui.tsx` (page header, badge, field, empty, warning, error, dialog),
  `src/components/shell/` (navigation, theme toggle, icons), `src/components/feedback/`
  (`useConfirm`, `useToast`; never `window.confirm`).
- Add a new section to the `ITEMS` list in `src/components/shell/navigation.tsx` only when its screen
  exists, and update that file's active-item rule.
- Derived for this product: name "Report Studio", logo letters "RS", storage keys
  `reportstudio-theme` / `reportstudio-rail`, and no account menu until sign-in exists.
- Check contrast with `pnpm --filter @vtu-report-studio/web contrast` (also run in CI).

## 5. Run it locally

```bash
cp .env.example .env
docker compose up -d postgres
cd apps/api && uv sync --all-groups && uv run alembic upgrade head
uv run python -m app.scripts.sync_templates
uv run uvicorn app.main:app --reload --port 8000
# second terminal, from apps/api: process queued import jobs
uv run python -m app.worker.imports loop
# third terminal, from the repository root
pnpm install && pnpm --filter @vtu-report-studio/web dev
```

`.env.example` runs in development mode with authentication disabled, so there is no login. If port
8000 is taken, use another port and set `NEXT_PUBLIC_API_BASE_URL` to match.

API checks in Linux containers (useful where the host blocks the virtualenv):

```bash
node scripts/test-api-docker.mjs
```

The web/API contract is [19-web-api-contract.md](19-web-api-contract.md); change it together with
the code.
