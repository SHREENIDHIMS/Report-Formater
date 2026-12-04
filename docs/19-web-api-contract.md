# Web ↔ API contract (working slice: dashboard, projects, upload)

Shared agreement between the web app and the API. Base URL: `NEXT_PUBLIC_API_BASE_URL`
(default `http://localhost:8000/api/v1`). Change this file when a contract changes.

## Conventions

- Auth: `Authorization: Bearer <token>`. With the API's development bypass (`AUTH_DISABLED=true`)
  no header is needed.
- Every response has an `X-Request-ID` header.
- Errors: `{"error": {"code", "message", "request_id", "details": [{"code", "field"?}]}}`.
  `message` is safe to show to the student.
- IDs are UUID strings; timestamps are ISO 8601 with timezone.

## Account, projects, reports (implemented)

| Request | Success |
|---|---|
| `GET /me` | `{id, email, display_name, created_at}` |
| `POST /projects` `{title, university_code?: "VTU", report_type?: "final_year_project", course_code?, branch_code?, scheme_code?, academic_year?}` | 201 `Project` |
| `GET /projects?status=active\|archived&limit=1..100&offset=` | `{items: Project[]}` |
| `GET /projects/{id}` | `Project` |
| `PATCH /projects/{id}` `{title?, status?, course_code?, branch_code?, scheme_code?, academic_year?}` (null clears the last four) | `Project` |
| `DELETE /projects/{id}` | 204 |
| `POST /projects/{id}/documents` `{title, mode: "automatic"\|"manual"\|"hybrid"}` | 201 `Document` |
| `GET /projects/{id}/documents` | `{items: Document[]}` |
| `GET /documents/{id}` | `Document` |
| `GET /documents/{id}/versions` | `{items: Version[]}` newest first |

- `Project`: `{id, title, university_code, report_type, course_code, branch_code, scheme_code, academic_year, status, created_at, updated_at}` (unset codes are null)
- `Document`: `{id, project_id, title, mode, head_version_id, created_at, updated_at}`
- `Version`: `{id, version_number, parent_version_id, source_kind, template_version_id, mime_type, size_bytes, sha256, page_count, pipeline_version, created_at}`
- Title: 1–300 characters, no control characters. Codes: ≤32; academic year ≤16.

## Templates (TPL-001, public read-only)

No auth header is required: a student can inspect templates before signing in. No endpoint accepts
a status, a verification claim or a rule package from the client.

| Request | Success |
|---|---|
| `GET /templates?university=VTU&course=BE&report_type=final_year_project&include_deprecated=false` | `TemplateSummary[]` |
| `GET /templates/{template_id}` | `TemplateDetail` (summary + `versions[]` + `sources[]`) |
| `GET /templates/{template_id}/versions` | `TemplateVersionSummary[]` newest first |
| `GET /templates/{template_id}/versions/{version_id}` | `TemplateVersionSummary` |
| `GET /templates/{template_id}/versions/{version_id}/rules` | the validated rule package the validator applies |

- `TemplateSummary`: `{id, university_code, template_key, display_name, description, applicability, latest_version}`
- `TemplateVersionSummary`: `{id, version, status, is_verified, verified_at, verified_by, published_at, effective_from, effective_to, publication_blockers[], rule_count, section_count}`
- `status`: `draft` | `research-draft` | `research_review` | `verified` | `published` | `deprecated`
- `is_verified` is derived from `status` (only `verified`/`published`); it is never a score or an
  approval. The VTU package is `research-draft`, so `is_verified` is `false` and
  `publication_blockers` is non-empty. The UI must show the status and blockers verbatim.
- Filtering uses the stored applicability scope. `course` is case-insensitive.

## Upload and jobs (UPLOAD-001)

Three steps. Each upload creates a new report (`Document`) with version 1.

1. `POST /uploads/initiate` with header `Idempotency-Key` (1–128 characters, new per file chosen)
   `{project_id, file_name, size_bytes, sha256, mode: "automatic"|"hybrid", title?, template_version_id?}`
   → 201 `{upload_id, status, method: "PUT", upload_url, max_bytes, expires_at}`.
   `file_name` must end in `.docx`, have at least one character before it, be ≤255 characters and
contain no slashes or control characters. `sha256` is lowercase hex of the file.
   `upload_url` is a path relative to the API base URL. `title` defaults to the file name without extension.
   `template_version_id` is the version the student chose (WEB-003). It is stored on the upload and pinned
   onto version 1. The server refuses a missing, deprecated or out-of-scope template; it is optional so
   uploads still work on a server with no synced template.
2. `PUT {upload_url}` with the raw file bytes, `Content-Type: application/octet-stream` → 204.
3. `POST /uploads/{upload_id}/complete` with header `Idempotency-Key` (any new key; reuse it on retry)
   → 200 `{upload_id, status: "completed", document_id, version_id, job_id, warnings: string[]}`.

`GET /uploads/{upload_id}` → `{upload_id, project_id, file_name, size_bytes, status, expires_at,
document_id, version_id, job_id, error_code, warnings, template_version_id}` (ids null until completed).
`status`: `awaiting_content` | `received` | `completed` | `rejected`.

WEB-003: the new-report screen lists templates filtered by the project's `university_code`, `course_code`
and `report_type`. When the list is non-empty the student must choose one, and must tick the applicability
confirmation when `requires_user_confirmation` is true. When the list is empty the screen says so and the
upload continues without a pinned template. The chosen version is pinned onto version 1; formatting is not
applied yet, and the UI says so.

`GET /jobs/{job_id}` → `{id, project_id, document_id, input_version_id, job_type, status,
progress_percent, error_code, error_message, created_at, started_at, finished_at}`.
`GET /documents/{id}/jobs` → `{items: Job[]}` newest first.

`status`: `queued` | `running` | `succeeded` | `failed` | `cancelled`.
DOC-003 processes `import` jobs. The job is `queued` until the worker claims it, then `running`, then
`succeeded` (or `failed` with a safe `error_code`). Import failures do not delete the original version.
`GET /documents/{document_id}/versions/{version_id}/import-profile` → `{document_id, version_id,
job_id, job_status, profile}`. `profile` is null until the worker stores it. The profile contains
`schema_version`, `checksum_sha256`, `parsed_ok`, `totals`, `support_counts`, `features`, `unsupported_elements`,
`warnings` and `package_validation`; it is an inventory, not a validation score or approval.

Import job failure codes (safe to show; no document text):
`IMPORT_PARSE_FAILED`, `IMPORT_INPUT_MISSING`, `IMPORT_CHECKSUM_MISMATCH`, `IMPORT_FAILED`,
`IMPORT_WRONG_JOB_TYPE`, `IMPORT_WORKER_LOST`.

WEB-004: the report screen polls `GET /jobs/{job_id}` every 3 seconds while the job is `queued` or
`running`, and stops when it is terminal. When the job is `succeeded` or `failed` it loads the import
profile for `input_version_id` and shows document totals, support counts, features grouped by support
level, unsupported elements, warnings and package checks. It labels the result an inventory, not a
score or an approval. A failed parse still shows the stored profile; other failures show the safe
explanation and no inventory. The panel never shows document text.

`warnings` codes: `EXTERNAL_LINKS` (the file references external targets; they are not fetched).

| Error code | HTTP | When |
|---|---|---|
| `VALIDATION_ERROR` | 422 | bad fields or missing `Idempotency-Key` |
| `UPLOAD_TOO_LARGE` | 413 | declared or actual size over the limit (50 MB default) |
| `UPLOAD_SIZE_MISMATCH` / `UPLOAD_CHECKSUM_MISMATCH` | 422 | bytes differ from what was declared; retry the PUT |
| `UPLOAD_CONTENT_MISSING` | 409 | complete before PUT |
| `UPLOAD_NOT_ACCEPTING` | 409 | upload already completed or rejected |
| `UPLOAD_EXPIRED` | 410 | start again |
| `IDEMPOTENCY_CONFLICT` | 409 | key reused for something else |
| `PROJECT_ARCHIVED` | 409 | restore the project first |
| `TEMPLATE_UNAVAILABLE` | 422 | template version missing or deprecated; choose another |
| `TEMPLATE_NOT_APPLICABLE` | 422 | template course or report type does not match the project |
| `DOCX_REJECTED` | 422 | failed safety checks (`details[].code`: `NOT_A_DOCX`, `ARCHIVE_UNSAFE`, `MACROS_OR_EMBEDDED_OBJECTS`, `ARCHIVE_TOO_LARGE`) |
| `MALWARE_DETECTED` | 422 | scanner flagged the file |
| `SCAN_UNAVAILABLE` | 503 | retry later |
| `NOT_FOUND` | 404 | missing or not yours |

## Not available yet (do not fake in the UI)

Formatting preview, editor, validation findings, export, payment. The import inventory is shown
(WEB-004), but it describes the source file only.
