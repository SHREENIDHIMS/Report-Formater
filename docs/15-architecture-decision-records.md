# Architecture Decision Records

## ADR-001 — Student-first independent SaaS
**Status:** Accepted for MVP.  
**Decision:** Students can register and use the product without college/faculty onboarding.  
**Reason:** Direct student value and lower go-to-market friction.  
**Consequence:** Templates need source provenance and clear status; user-supplied college addenda may be needed. This is not a claim of institutional approval.

## ADR-002 — VTU-first scope
**Status:** Accepted for MVP.  
**Decision:** Start with VTU B.E./B.Tech. project reports; expand only after validation.  
**Reason:** Focus and ability to verify a narrow format set.  
**Consequence:** Scheme/cohort and college differences must be resolved before template publication.

## ADR-003 — Deterministic formatting engine
**Status:** Accepted.  
**Decision:** Layout comes from structured rules; AI does not determine margins/font/numbering.  
**Reason:** Reproducibility, explainability and reduced hallucination risk.  
**Consequence:** More upfront document engineering, but testable output.

## ADR-004 — Immutable original and versioned transformations
**Status:** Accepted.  
**Decision:** Original upload stays immutable; every transformation creates a new document version and operation/change report.  
**Reason:** Avoid data loss and enable undo/audit.

## ADR-005 — Server-rendered PDF preview
**Status:** Proposed, must validate in spike.  
**Decision:** Use isolated LibreOffice rendering as canonical preview/export path.  
**Reason:** Browser CSS pagination does not reliably match Word/office output.  
**Consequence:** Rendering is asynchronous and resource intensive; fonts and LibreOffice version must be pinned.

## ADR-006 — Structured editor plus controlled DOCX bridge
**Status:** Proposed.  
**Decision:** Use Tiptap/ProseMirror for structured authoring, not as a universal DOCX round-trip engine.  
**Reason:** Rich editing and semantic content model are valuable, but arbitrary Office features exceed a browser editor's native model.  
**Consequence:** Import capability is explicitly scoped and feature-tested.

## ADR-007 — Modular monolith plus isolated document worker
**Status:** Accepted for initial architecture.  
**Decision:** FastAPI modular monolith; separate worker for document parsing/rendering.  
**Reason:** Simpler than microservices while isolating untrusted CPU-heavy document processing.

## ADR-008 — Per-report monetization first
**Status:** Accepted for pricing experiments.  
**Decision:** Start with one-time report/project purchase; test 30/90-day revision window.  
**Reason:** Academic report use is seasonal; monthly recurrence is unproven.

## ADR-010 — Provider-neutral JWT verification
**Status:** Accepted (AUTH-001); the choice of Clerk itself remains proposed.  
**Decision:** The API verifies RS256 session tokens against the issuer's JWKS behind an `AuthProvider` adapter, using the new dependency `pyjwt[crypto]`. Accounts are created on first verified request, keyed by token subject; an `email` claim is required (with Clerk, add it to the session token).  
**Reason:** No vendor SDK or secret key is needed to verify tokens, and the domain stays decoupled.  
**Consequence:** Sign-in/out UI belongs to the web app. Revoked sessions stay valid until the short-lived token expires. `AUTH_DISABLED` is a development-only bypass that refuses to start elsewhere.

## ADR-009 — No college portal in MVP
**Status:** Accepted.  
**Decision:** Do not build institutional onboarding or approval workflow initially.  
**Reason:** Direct-to-student product scope.  
**Consequence:** A future template curation process can be internal/admin-only and does not require public college accounts.

## ADR-011 — Template registry stores declared status verbatim and gates trust claims
**Status:** Accepted (implemented by TPL-001).  
**Decision:**
- A template package is `manifest.yaml` + `rules.yaml` in one directory; loading fails if id/version/status/schema_version disagree between them. No defaults are substituted.
- The declared status string is checked against an explicit list (`draft`, `research-draft`, `research_review`, `verified`, `published`, `deprecated`); an unknown value is an error, never a silent fallback.
- `research-draft` is a first-class lifecycle state (migration `0003`), because the VTU package declares it and remapping it would misstate the template's trust level.
- Trust gates: `verified`/`published` require `verified_by` + `verified_at` and an empty `publication_blockers`; `published` additionally requires an explicit `published_at` supplied by the caller. The service refuses to fabricate any of these.
- Versions in `draft`/`research-draft`/`research_review` may be refreshed in place on re-sync; `verified`/`published`/`deprecated` versions are frozen and re-sync is a no-op.
- The registry HTTP surface is read-only and public so students can inspect status and provenance before signing in.
**Reason:** The product's credibility rests on never overstating what a template is. These rules are cheap to encode and expensive to correct after a student has paid.  
**Consequence:** Publishing a template is an explicit, data-complete act rather than a side effect of syncing files. Admin write endpoints remain out of scope until TPL-002.

## ADR-012 — The processing-job table is the queue for DOC-003
**Status:** Accepted for the first worker (DOC-003). Revisit when latency or throughput needs a broker.  
**Decision:** A worker claims a `processing_jobs` row with a conditional `UPDATE ... WHERE status = 'queued'`, then parses the immutable original and records the result. `python -m app.worker.imports` provides `run`, `drain` and `loop` modes. Redis + Celery remain declared dependencies but are not on the import path yet.  
**Reason:** The job row already exists and must be authoritative for status, attempts and safe errors. Adding a broker now would create two sources of truth and a second failure mode without improving the MVP's throughput. The conditional UPDATE already makes concurrent workers safe.  
**Consequence:** Dispatch latency is the poll interval (2 s by default), not push. A worker that dies mid-job leaves `running`; `recover_stale` requeues it until the attempt limit, then marks it `IMPORT_WORKER_LOST`. Move to Celery/Redis when render/export fan-out or queue depth makes polling insufficient, and keep the database row authoritative either way.

## ADR-013 — Derived import metadata may be recorded on an immutable version
**Status:** Accepted (implemented by DOC-003, migration `0005`).  
**Decision:** The document-version trigger still rejects every content update, but permits `import_profile_json` to be filled or replaced. The worker writes the inventory there after the upload transaction commits.  
**Reason:** DOC-003 runs asynchronously, so it cannot populate the column at insert time. A separate profile table would duplicate the version's identity and leave the existing column unused. The profile is derived analysis output; the original bytes, checksum, object key and template pin remain immutable.  
**Consequence:** Re-analysis can replace the inventory without creating a version, and the job row records each attempt. Content immutability is still enforced and tested. If profiles ever need an append-only audit history, move them to a dedicated table rather than widening the trigger further.

## ADR-014 — Document IR v1 is a lossy, provenance-linked view; the original package stays authoritative
**Status:** Accepted (implemented by DOC-004).  
**Decision:**
- `DocumentIR` v1 is a Pydantic model (`app/document_engine/ir`) with a discriminated block union: `paragraph`, `heading`, `list`, `table`, `image`. Unknown block kinds are rejected.
- Imported blocks carry `SourceProvenance` (source version, importer version, part, body index, paragraph/table/image index, relationship id). Manually authored content may omit it.
- `build_import_ir` maps only structures the importer actually represents. Empty paragraphs, nested tables, floating-image placement and anything classified `warn_limited`/`unsupported` are not represented as editable content; each is written to `limitations` and remains in the immutable original.
- Mapping is deterministic: block/section ids depend only on source positions and the importer version. Level-1 headings start sections; lower headings become `heading` blocks; numbering is resolved from paragraph properties and, when absent, from the paragraph style.
- A parse failure returns an empty IR with an explicit limitation instead of invented content.
**Reason:** DOC-004 has to give the formatter and editor a stable shape without pretending the IR round-trips every DOCX feature. Recording provenance and limitations is the only honest way to keep the original as the source of truth while still enabling later transforms.  
**Consequence:** FMT-001/FMT-002 operate on IR blocks and must consult `limitations` before promising fidelity. Preserving nested tables, floating anchors, equations, fields or tracked changes needs a later IR revision and new mapping tests; until then the UI must disclose that they are preserved but not editable. No API or UI exposes the IR yet.

