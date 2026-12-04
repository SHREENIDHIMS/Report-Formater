import type { TaskStatus } from "../../server/tasks/contract";

export function statusLabel(status: TaskStatus): string {
  return status.toLowerCase().replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
}

export function StatusBadge({ status }: { status: TaskStatus }) {
  const tone = status === "VERIFIED_COMPLETE" ? "ok" : status === "BLOCKED" ? "danger" : status === "SUBMITTED" || status === "CHANGES_REQUESTED" ? "warn" : status === "IN_PROGRESS" ? "info" : "neutral";
  const glyph = status === "VERIFIED_COMPLETE" ? "✓" : status === "BLOCKED" ? "!" : status === "IN_PROGRESS" ? "◐" : status === "SUBMITTED" ? "↗" : "○";
  return <span className={`it-badge it-badge-${tone}`}><span aria-hidden="true">{glyph}</span>{statusLabel(status)}</span>;
}
