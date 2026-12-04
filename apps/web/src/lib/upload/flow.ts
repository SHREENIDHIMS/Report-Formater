/** The initiate -> PUT -> complete sequence from docs/19-web-api-contract.md. */
import { ApiError } from "../api/errors.ts";
import type { CompletedUpload, InitiatedUpload, Upload, UploadInitiate } from "../api/types.ts";

export type UploadStep = "initiate" | "put" | "complete";

export interface UploadApi {
  initiateUpload(body: UploadInitiate, key: string, signal?: AbortSignal): Promise<InitiatedUpload>;
  putContent(
    url: string,
    file: Blob,
    onProgress: (fraction: number) => void,
    signal?: AbortSignal,
  ): Promise<void>;
  completeUpload(uploadId: string, key: string, signal?: AbortSignal): Promise<CompletedUpload>;
  getUpload(uploadId: string, signal?: AbortSignal): Promise<Upload>;
}

/**
 * What survives between retries. Keeping the same object keeps the same
 * Idempotency-Keys, so a retry can never create a second report.
 */
export interface UploadAttempt {
  fingerprint: string;
  initiateKey: string;
  completeKey: string;
  upload: { id: string; url: string } | null;
  contentSent: boolean;
}

/** Returns the previous attempt only if the request it would send is unchanged. */
export function attemptFor(
  previous: UploadAttempt | null,
  body: UploadInitiate,
  newKey: () => string = () => crypto.randomUUID(),
): UploadAttempt {
  const fingerprint = JSON.stringify([
    body.project_id,
    body.file_name,
    body.size_bytes,
    body.sha256,
    body.mode,
    body.title ?? null,
    body.template_version_id ?? null,
  ]);
  if (previous?.fingerprint === fingerprint) return previous;
  return {
    fingerprint,
    initiateKey: newKey(),
    completeKey: newKey(),
    upload: null,
    contentSent: false,
  };
}

const REJECTION_MESSAGES: Record<string, string> = {
  DOCX_REJECTED: "This file did not pass the safety checks for Word documents.",
  MALWARE_DETECTED: "The security scanner flagged this file, so it was not accepted.",
  UPLOAD_EXPIRED: "This upload expired. Start it again.",
};

/**
 * Asks the API where an upload stands when its answer disagrees with ours, for
 * example after a response was lost. Returns the result if the upload already
 * completed; otherwise records whether the bytes still need to be sent.
 */
async function reconcile(
  attempt: UploadAttempt,
  uploadId: string,
  api: UploadApi,
  signal?: AbortSignal,
): Promise<CompletedUpload | null> {
  const upload = await api.getUpload(uploadId, signal);
  if (upload.status === "completed" && upload.document_id && upload.version_id && upload.job_id) {
    return {
      upload_id: upload.upload_id,
      status: "completed",
      document_id: upload.document_id,
      version_id: upload.version_id,
      job_id: upload.job_id,
      warnings: upload.warnings,
    };
  }
  if (upload.status === "rejected") {
    const code = upload.error_code ?? "UPLOAD_NOT_ACCEPTING";
    throw new ApiError(422, code, REJECTION_MESSAGES[code] ?? "This upload was rejected.");
  }
  attempt.contentSent = upload.status === "received";
  return null;
}

const RESEND_CODES = ["UPLOAD_CONTENT_MISSING", "UPLOAD_SIZE_MISMATCH", "UPLOAD_CHECKSUM_MISMATCH"];

/** Runs, or resumes, an upload. `attempt` is updated in place as steps succeed. */
export async function runUpload(options: {
  api: UploadApi;
  attempt: UploadAttempt;
  body: UploadInitiate;
  file: Blob;
  onStep: (step: UploadStep) => void;
  onProgress: (fraction: number) => void;
  signal?: AbortSignal;
}): Promise<CompletedUpload> {
  const { api, attempt, body, file, onStep, onProgress, signal } = options;

  if (!attempt.upload) {
    onStep("initiate");
    const started = await api.initiateUpload(body, attempt.initiateKey, signal);
    attempt.upload = { id: started.upload_id, url: started.upload_url };
    attempt.contentSent = started.status === "received";
    if (started.status === "completed" || started.status === "rejected") {
      const finished = await reconcile(attempt, started.upload_id, api, signal);
      if (finished) return finished;
    }
  }
  const upload = attempt.upload;

  if (!attempt.contentSent) {
    onStep("put");
    onProgress(0);
    try {
      await api.putContent(upload.url, file, onProgress, signal);
      attempt.contentSent = true;
    } catch (error) {
      if (!(error instanceof ApiError) || error.code !== "UPLOAD_NOT_ACCEPTING") throw error;
      const finished = await reconcile(attempt, upload.id, api, signal);
      if (finished) return finished;
      if (!attempt.contentSent) throw error;
    }
  }

  onStep("complete");
  try {
    return await api.completeUpload(upload.id, attempt.completeKey, signal);
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    if (RESEND_CODES.includes(error.code)) attempt.contentSent = false;
    if (error.code === "UPLOAD_NOT_ACCEPTING") {
      const finished = await reconcile(attempt, upload.id, api, signal);
      if (finished) return finished;
    }
    throw error;
  }
}

/**
 * retry   - same attempt, same keys
 * restart - discard the attempt; the same file gets new keys
 * replace - this file will not be accepted; choose another
 */
export type Recovery = "retry" | "restart" | "replace";

export function recoveryFor(code: string): Recovery {
  switch (code) {
    case "DOCX_REJECTED":
    case "MALWARE_DETECTED":
    case "UPLOAD_TOO_LARGE":
      return "replace";
    case "UPLOAD_EXPIRED":
    case "IDEMPOTENCY_CONFLICT":
    case "UPLOAD_NOT_ACCEPTING":
    case "TEMPLATE_UNAVAILABLE":
    case "TEMPLATE_NOT_APPLICABLE":
    case "VALIDATION_ERROR":
    case "NOT_FOUND":
      return "restart";
    default:
      return "retry";
  }
}

const REJECTION_DETAILS: Record<string, string> = {
  NOT_A_DOCX: "The file is not a valid .docx document. Open it in your word processor and save it again as .docx.",
  ARCHIVE_UNSAFE: "The file's internal structure is not safe to open. Save a fresh copy as .docx and try that.",
  MACROS_OR_EMBEDDED_OBJECTS: "The file contains macros or embedded objects, which are not accepted. Keep your original, remove them from a copy, and upload the copy.",
  ARCHIVE_TOO_LARGE: "The file expands to more data than can safely be processed. Try compressing large images in a copy.",
};

/** Extra guidance beyond the API's own message. */
export function explainError(error: ApiError): string[] {
  if (error.code === "DOCX_REJECTED") {
    return error.details.map((detail) => REJECTION_DETAILS[detail.code] ?? `Check failed: ${detail.code}`);
  }
  if (error.code === "UPLOAD_SIZE_MISMATCH" || error.code === "UPLOAD_CHECKSUM_MISMATCH") {
    return ["The file received did not match the file you chose. Retrying sends it again. If you edited the file after choosing it, choose it again."];
  }
  if (error.code === "SCAN_UNAVAILABLE") return ["Wait a little, then retry."];
  if (error.code === "UPLOAD_EXPIRED") return ["Starting again sends the file as a new upload."];
  if (error.code === "PROJECT_ARCHIVED") return ["Restore the project, then retry."];
  if (error.code === "TEMPLATE_UNAVAILABLE") {
    return ["This template is no longer available for new reports. Choose another template, then start again."];
  }
  if (error.code === "TEMPLATE_NOT_APPLICABLE") {
    return ["This template does not apply to this project's course or report type. Choose another template, then start again."];
  }
  return [];
}

export function describeWarning(code: string): string {
  if (code === "EXTERNAL_LINKS") {
    return "Your file refers to external targets (for example linked images or templates). They were not fetched.";
  }
  return `The server reported a warning: ${code}`;
}
