export interface ErrorDetail {
  code: string;
  field?: string;
}

/** Every failed API call surfaces as this. `message` is safe to show to the student. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;
  readonly details: ErrorDetail[];

  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string | null = null,
    details: ErrorDetail[] = [],
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.details = details;
  }
}

export function networkError(): ApiError {
  return new ApiError(
    0,
    "NETWORK_ERROR",
    "We could not reach the server. Check your connection and try again.",
  );
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;
  return new ApiError(0, "CLIENT_ERROR", "Something went wrong in this browser. Try again.");
}

export function parseErrorBody(status: number, body: string, requestId: string | null): ApiError {
  try {
    const { error } = JSON.parse(body) as {
      error?: { code?: unknown; message?: unknown; request_id?: unknown; details?: unknown };
    };
    if (error && typeof error.code === "string" && typeof error.message === "string") {
      return new ApiError(
        status,
        error.code,
        error.message,
        typeof error.request_id === "string" ? error.request_id : requestId,
        Array.isArray(error.details) ? (error.details as ErrorDetail[]) : [],
      );
    }
  } catch {
    // Not the agreed error shape (for example a proxy page); fall through.
  }
  return new ApiError(
    status,
    "UNEXPECTED_RESPONSE",
    "The server sent a response we could not read. Try again.",
    requestId,
  );
}
