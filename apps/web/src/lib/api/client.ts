import { getToken } from "../auth/token.ts";
import { ApiError, networkError, parseErrorBody } from "./errors.ts";
import type {
  CompletedUpload,
  ImportProfileResponse,
  InitiatedUpload,
  Job,
  Project,
  ProjectCreate,
  ProjectStatus,
  ProjectUpdate,
  ReportDocument,
  TemplateDetail,
  TemplateSummary,
  Upload,
  UploadInitiate,
  Version,
} from "./types.ts";
import { apiUrl, DEFAULT_API_BASE_URL } from "./url.ts";

const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || DEFAULT_API_BASE_URL;

async function authHeaders(): Promise<Record<string, string>> {
  const token = await getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  idempotencyKey?: string;
  signal?: AbortSignal;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = await authHeaders();
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (options.idempotencyKey) headers["Idempotency-Key"] = options.idempotencyKey;

  let response: Response;
  let text: string;
  try {
    response = await fetch(apiUrl(BASE_URL, path), {
      method: options.method ?? "GET",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: options.signal,
      cache: "no-store",
    });
    text = await response.text();
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw networkError();
  }
  const requestId = response.headers.get("X-Request-ID");
  if (!response.ok) throw parseErrorBody(response.status, text, requestId);
  if (response.status === 204) return undefined as T;
  try {
    return JSON.parse(text) as T;
  } catch {
    throw parseErrorBody(response.status, text, requestId);
  }
}

/** XMLHttpRequest rather than fetch, because only it reports upload progress. */
async function putContent(
  uploadUrl: string,
  file: Blob,
  onProgress: (fraction: number) => void,
  signal?: AbortSignal,
): Promise<void> {
  const url = apiUrl(BASE_URL, uploadUrl);
  const headers = { ...(await authHeaders()), "Content-Type": "application/octet-stream" };
  signal?.throwIfAborted();

  await new Promise<void>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const abort = () => xhr.abort();
    const done = () => signal?.removeEventListener("abort", abort);
    xhr.open("PUT", url);
    for (const [name, value] of Object.entries(headers)) xhr.setRequestHeader(name, value);
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(event.loaded / event.total);
    };
    xhr.onload = () => {
      done();
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve();
        return;
      }
      reject(parseErrorBody(xhr.status, xhr.responseText, xhr.getResponseHeader("X-Request-ID")));
    };
    xhr.onerror = () => {
      done();
      reject(networkError());
    };
    xhr.onabort = () => {
      done();
      reject(new ApiError(0, "UPLOAD_CANCELLED", "The upload was cancelled."));
    };
    signal?.addEventListener("abort", abort);
    xhr.send(file);
  });
}

const id = encodeURIComponent;

export interface TemplateQuery {
  university?: string;
  course?: string;
  report_type?: string;
  include_deprecated?: boolean;
}

export const api = {
  listProjects: (status: ProjectStatus, limit: number, offset: number, signal?: AbortSignal) =>
    request<{ items: Project[] }>(`/projects?status=${status}&limit=${limit}&offset=${offset}`, {
      signal,
    }),
  getProject: (projectId: string, signal?: AbortSignal) =>
    request<Project>(`/projects/${id(projectId)}`, { signal }),
  createProject: (body: ProjectCreate) => request<Project>("/projects", { method: "POST", body }),
  updateProject: (projectId: string, body: ProjectUpdate) =>
    request<Project>(`/projects/${id(projectId)}`, { method: "PATCH", body }),
  deleteProject: (projectId: string) =>
    request<void>(`/projects/${id(projectId)}`, { method: "DELETE" }),
  listDocuments: (projectId: string, signal?: AbortSignal) =>
    request<{ items: ReportDocument[] }>(`/projects/${id(projectId)}/documents`, { signal }),
  getDocument: (documentId: string, signal?: AbortSignal) =>
    request<ReportDocument>(`/documents/${id(documentId)}`, { signal }),
  listVersions: (documentId: string, signal?: AbortSignal) =>
    request<{ items: Version[] }>(`/documents/${id(documentId)}/versions`, { signal }),
  getJob: (jobId: string, signal?: AbortSignal) => request<Job>(`/jobs/${id(jobId)}`, { signal }),
  listDocumentJobs: (documentId: string, signal?: AbortSignal) =>
    request<{ items: Job[] }>(`/documents/${id(documentId)}/jobs`, { signal }),
  getImportProfile: (documentId: string, versionId: string, signal?: AbortSignal) =>
    request<ImportProfileResponse>(
      `/documents/${id(documentId)}/versions/${id(versionId)}/import-profile`,
      { signal },
    ),

  listTemplates: (query: TemplateQuery = {}, signal?: AbortSignal) => {
    const params = new URLSearchParams();
    if (query.university) params.set("university", query.university);
    if (query.course) params.set("course", query.course);
    if (query.report_type) params.set("report_type", query.report_type);
    if (query.include_deprecated) params.set("include_deprecated", "true");
    const suffix = params.size > 0 ? `?${params.toString()}` : "";
    return request<TemplateSummary[]>(`/templates${suffix}`, { signal });
  },
  getTemplate: (templateId: string, signal?: AbortSignal) =>
    request<TemplateDetail>(`/templates/${id(templateId)}`, { signal }),

  initiateUpload: (body: UploadInitiate, idempotencyKey: string, signal?: AbortSignal) =>
    request<InitiatedUpload>("/uploads/initiate", {
      method: "POST",
      body,
      idempotencyKey,
      signal,
    }),
  putContent,
  completeUpload: (uploadId: string, idempotencyKey: string, signal?: AbortSignal) =>
    request<CompletedUpload>(`/uploads/${id(uploadId)}/complete`, {
      method: "POST",
      idempotencyKey,
      signal,
    }),
  getUpload: (uploadId: string, signal?: AbortSignal) =>
    request<Upload>(`/uploads/${id(uploadId)}`, { signal }),
};
