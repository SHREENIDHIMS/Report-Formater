/** Presentation rules for the DOC-003 import inventory (WEB-004).
 *
 * The API stores a factual inventory. This module only turns those values into
 * labels and ordering; it never upgrades a support level or implies that an
 * inventory is a validation result or an approval.
 */
import type {
  ImportFeature,
  ImportProfile,
  ImportSupportCounts,
  ImportSupportLevel,
  ImportTotals,
  JobStatus,
} from "./api/types.ts";

export type ImportTone = "ok" | "info" | "warn" | "danger" | "neutral";

/** Most useful first: what works, then what is limited, then what is not. */
export const SUPPORT_ORDER: readonly ImportSupportLevel[] = [
  "supported",
  "preserved_not_editable",
  "warn_limited",
  "unsupported",
];

const SUPPORT_LABELS: Record<ImportSupportLevel, string> = {
  supported: "Supported",
  preserved_not_editable: "Preserved, not editable",
  warn_limited: "Limited support",
  unsupported: "Not supported",
};

const SUPPORT_TONES: Record<ImportSupportLevel, ImportTone> = {
  supported: "ok",
  preserved_not_editable: "info",
  warn_limited: "warn",
  unsupported: "danger",
};

/** An unknown level is shown verbatim rather than hidden behind a nicer word. */
export function supportLabel(level: string): string {
  return SUPPORT_LABELS[level as ImportSupportLevel] ?? level;
}

export function supportTone(level: string): ImportTone {
  return SUPPORT_TONES[level as ImportSupportLevel] ?? "neutral";
}

export interface FeatureGroup {
  level: ImportSupportLevel;
  label: string;
  tone: ImportTone;
  features: ImportFeature[];
}

/** Group features in support order, leaving out empty groups. */
export function groupFeatures(features: readonly ImportFeature[]): FeatureGroup[] {
  return SUPPORT_ORDER.map((level) => ({
    level,
    label: supportLabel(level),
    tone: supportTone(level),
    features: features.filter((feature) => feature.support === level),
  })).filter((group) => group.features.length > 0);
}

export function supportCount(counts: ImportSupportCounts, level: ImportSupportLevel): number {
  return counts[level];
}

/** Total detected feature kinds, matching the stored support counts. */
export function detectedFeatureCount(counts: ImportSupportCounts): number {
  return SUPPORT_ORDER.reduce((total, level) => total + counts[level], 0);
}

export interface TotalRow {
  label: string;
  value: number;
}

export function totalRows(totals: ImportTotals): TotalRow[] {
  return [
    { label: "Paragraphs", value: totals.paragraphs },
    { label: "Headings", value: totals.headings },
    { label: "Tables", value: totals.tables },
    { label: "Images", value: totals.images },
    { label: "Sections", value: totals.sections },
    { label: "Text runs", value: totals.runs },
  ];
}

/** A short, honest headline for the stored profile. */
export function profileHeadline(profile: ImportProfile): string {
  if (!profile.parsed_ok) return "The file could not be read as a Word document.";
  const counts = profile.support_counts;
  const limited = counts.warn_limited + counts.unsupported;
  if (limited === 0) return "Everything detected is supported or preserved as-is.";
  return `${limited} detected ${limited === 1 ? "kind needs" : "kinds need"} attention before formatting.`;
}

/** True while the worker may still change the job, so the screen should poll. */
export function isActiveJob(status: JobStatus): boolean {
  return status === "queued" || status === "running";
}

const ERROR_MESSAGES: Record<string, string> = {
  IMPORT_PARSE_FAILED:
    "The file could not be read as a Word document. Your saved original is unchanged.",
  IMPORT_INPUT_MISSING:
    "The stored file could not be found. Your saved original is unchanged; upload the report again.",
  IMPORT_CHECKSUM_MISMATCH:
    "The stored file no longer matches its recorded checksum, so it was not inspected. Nothing was changed.",
  IMPORT_FAILED: "The inventory could not be built. Your saved original is unchanged.",
  IMPORT_WRONG_JOB_TYPE: "This job is not an import job, so there is no inventory to show.",
  IMPORT_WORKER_LOST:
    "The previous attempt stopped unexpectedly and was not retried automatically. Try again later.",
};

/** A safe explanation for a stored failure code, with a generic fallback. */
export function describeImportError(code: string | null): string | null {
  if (!code) return null;
  return ERROR_MESSAGES[code] ?? "The inventory could not be completed. Your saved original is unchanged.";
}
