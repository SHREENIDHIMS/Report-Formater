/** Shapes agreed in docs/19-web-api-contract.md. */

export type ProjectStatus = "active" | "archived";
export type DocumentMode = "automatic" | "manual" | "hybrid";
export type UploadMode = Exclude<DocumentMode, "manual">;

export interface Project {
  id: string;
  title: string;
  university_code: string;
  report_type: string;
  course_code: string | null;
  branch_code: string | null;
  scheme_code: string | null;
  academic_year: string | null;
  status: ProjectStatus;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreate {
  title: string;
  course_code?: string;
  branch_code?: string;
  scheme_code?: string;
  academic_year?: string;
}

export interface ProjectUpdate {
  title?: string;
  status?: ProjectStatus;
}

export interface ReportDocument {
  id: string;
  project_id: string;
  title: string;
  mode: DocumentMode;
  head_version_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface Version {
  id: string;
  version_number: number;
  parent_version_id: string | null;
  source_kind: string;
  template_version_id: string | null;
  mime_type: string;
  size_bytes: number;
  sha256: string;
  page_count: number | null;
  pipeline_version: string;
  created_at: string;
}

export type TemplateVersionStatus =
  | "draft"
  | "research-draft"
  | "research_review"
  | "verified"
  | "published"
  | "deprecated";

/** The stored applicability scope. Unknown keys are ignored, never guessed at. */
export interface TemplateApplicability {
  university?: { name?: string; code?: string };
  courses?: string[];
  scheme?: string | null;
  academic_cohort?: string | null;
  report_type?: string | null;
  branches?: string[];
  requires_user_confirmation?: boolean;
  note?: string | null;
}

export interface SourceReference {
  id: string | null;
  title: string | null;
  url: string | null;
  source_type: string | null;
  checked_date: string | null;
  used_for: string[];
}

export interface TemplateVersionSummary {
  id: string;
  version: string;
  status: TemplateVersionStatus;
  /** Derived from status by the API. Never a score or an approval. */
  is_verified: boolean;
  verified_at: string | null;
  verified_by: string | null;
  published_at: string | null;
  effective_from: string | null;
  effective_to: string | null;
  publication_blockers: string[];
  rule_count: number;
  section_count: number;
}

export interface TemplateSummary {
  id: string;
  university_code: string;
  template_key: string;
  display_name: string;
  description: string | null;
  applicability: TemplateApplicability;
  latest_version: TemplateVersionSummary;
}

export interface TemplateDetail extends TemplateSummary {
  versions: TemplateVersionSummary[];
  sources: SourceReference[];
}

export type UploadStatus = "awaiting_content" | "received" | "completed" | "rejected";

export interface UploadInitiate {
  project_id: string;
  file_name: string;
  size_bytes: number;
  sha256: string;
  mode: UploadMode;
  title?: string;
  /** The chosen template version, pinned to the first document version. */
  template_version_id?: string | null;
}

export interface InitiatedUpload {
  upload_id: string;
  status: UploadStatus;
  method: "PUT";
  upload_url: string;
  max_bytes: number;
  expires_at: string;
}

export interface CompletedUpload {
  upload_id: string;
  status: "completed";
  document_id: string;
  version_id: string;
  job_id: string;
  warnings: string[];
}

export interface Upload {
  upload_id: string;
  project_id: string;
  file_name: string;
  size_bytes: number;
  status: UploadStatus;
  expires_at: string;
  document_id: string | null;
  version_id: string | null;
  job_id: string | null;
  error_code: string | null;
  warnings: string[];
  template_version_id: string | null;
}

export type JobStatus = "queued" | "running" | "succeeded" | "failed" | "cancelled";

export interface Job {
  id: string;
  project_id: string;
  document_id: string | null;
  /** The version the job consumed. Used to fetch its import inventory. */
  input_version_id: string | null;
  job_type: string;
  status: JobStatus;
  progress_percent: number | null;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

/** DOC-003 classification of a detected construct. */
export type ImportSupportLevel =
  | "supported"
  | "preserved_not_editable"
  | "warn_limited"
  | "unsupported";

export interface ImportFeature {
  feature: string;
  count: number;
  support: ImportSupportLevel;
  notes: string | null;
  locations: string[];
}

export interface ImportPackageValidation {
  valid: boolean;
  errors: string[];
  warnings: string[];
  file_size_bytes: number;
  entry_count: number;
  has_content_types: boolean;
  has_document_part: boolean;
  has_document_rels: boolean;
  macro_parts: string[];
  path_traversal_entries: string[];
  suspicious_relationships: string[];
}

export interface ImportTotals {
  paragraphs: number;
  runs: number;
  headings: number;
  tables: number;
  images: number;
  sections: number;
}

export interface ImportSupportCounts {
  supported: number;
  preserved_not_editable: number;
  warn_limited: number;
  unsupported: number;
}

/** What the worker detected in one document version. Not a validation score. */
export interface ImportProfile {
  schema_version: string;
  checksum_sha256: string;
  parsed_ok: boolean;
  source_size_bytes: number;
  totals: ImportTotals;
  support_counts: ImportSupportCounts;
  features: ImportFeature[];
  unsupported_elements: string[];
  warnings: string[];
  package_validation: ImportPackageValidation | null;
}

export interface ImportProfileResponse {
  document_id: string;
  version_id: string;
  job_id: string | null;
  job_status: JobStatus | null;
  /** Null until the worker has stored the inventory. */
  profile: ImportProfile | null;
}
