export const DEFAULT_API_BASE_URL = "http://localhost:8000/api/v1";

/**
 * Joins a path onto the API base URL. Only relative paths are accepted, so a
 * response can never redirect an upload (and its token) to another host.
 */
export function apiUrl(base: string, path: string): string {
  if (/^[a-z][a-z0-9+.-]*:/i.test(path) || path.startsWith("//") || path.includes("\\")) {
    throw new Error("API paths must be relative to the API base URL.");
  }
  return `${base.replace(/\/+$/, "")}/${path.replace(/^\/+/, "")}`;
}
