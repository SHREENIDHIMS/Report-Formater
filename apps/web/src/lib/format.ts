import type { DocumentMode } from "./api/types.ts";

export const MODE_LABELS: Record<DocumentMode, string> = {
  automatic: "Automatic",
  manual: "Manual",
  hybrid: "Hybrid",
};

export function formatDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function isUuid(value: string): boolean {
  return UUID.test(value);
}

/** Mirrors the API's title rule: 1-300 characters, no control characters. */
export function checkTitle(value: string): string | null {
  const title = value.trim();
  if (!title) return "Enter a title.";
  if (title.length > 300) return "Use 300 characters or fewer.";
  if (/[\u0000-\u001f\u007f]/.test(title)) return "Remove tabs, line breaks or other control characters.";
  return null;
}
