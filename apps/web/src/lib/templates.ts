/** Presentation rules for the template picker (WEB-003).
 *
 * The API is the source of truth for status and applicability. This module only
 * turns those stored values into honest labels and decides whether the student
 * may continue; it never upgrades a status.
 */
import type { TemplateApplicability, TemplateSummary } from "./api/types.ts";

export type TemplateTone = "ok" | "info" | "warn" | "danger" | "neutral";

const STATUS_LABELS: Record<string, string> = {
  draft: "Draft",
  "research-draft": "Research draft",
  research_review: "Research review",
  verified: "Verified",
  published: "Published",
  deprecated: "Deprecated",
};

export function templateStatusLabel(status: string): string {
  // An unknown status is shown verbatim rather than hidden behind a friendlier word.
  return STATUS_LABELS[status] ?? status;
}

export function templateStatusTone(status: string): TemplateTone {
  switch (status) {
    case "verified":
    case "published":
      return "ok";
    case "deprecated":
      return "danger";
    case "research-draft":
    case "research_review":
      return "warn";
    default:
      return "neutral";
  }
}

export function requiresConfirmation(template: TemplateSummary): boolean {
  return template.applicability.requires_user_confirmation === true;
}

export interface TemplateGateInput {
  /** `null` while the list is loading; an empty array means none are published. */
  templates: readonly TemplateSummary[] | null;
  selected: TemplateSummary | null;
  confirmed: boolean;
}

/** Returns the reason uploads are blocked, or `null` when they may proceed. */
export function templateGate({ templates, selected, confirmed }: TemplateGateInput): string | null {
  if (templates === null) return "Wait for the template list to load.";
  // A fresh install with no synced package must stay usable: nothing to choose.
  if (templates.length === 0) return null;
  if (!selected) return "Choose the template you want recorded with your report.";
  if (requiresConfirmation(selected) && !confirmed) {
    return "Confirm that this template applies to your course and scheme.";
  }
  return null;
}

const REPORT_TYPES: Record<string, string> = {
  final_year_project: "Final year project",
};

function titleCase(value: string): string {
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function applicabilitySummary(applicability: TemplateApplicability): string[] {
  const parts: string[] = [];
  const courses = applicability.courses ?? [];
  if (courses.length > 0) parts.push(`Courses: ${courses.join(", ")}`);
  if (applicability.report_type) {
    parts.push(
      `Report type: ${REPORT_TYPES[applicability.report_type] ?? titleCase(applicability.report_type)}`,
    );
  }
  if (applicability.branches?.length) parts.push(`Branches: ${applicability.branches.join(", ")}`);
  parts.push(
    applicability.scheme
      ? `Scheme: ${applicability.scheme}`
      : "Scheme: not confirmed by the template",
  );
  return parts;
}
