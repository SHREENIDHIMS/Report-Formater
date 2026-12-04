import type { TaskPriority } from "../../server/tasks/contract";

export function PriorityBadge({ priority }: { priority: TaskPriority }) {
  const tone = priority === "URGENT" ? "danger" : priority === "HIGH" ? "warn" : priority === "MEDIUM" ? "info" : "neutral";
  const glyph = priority === "URGENT" ? "‼" : priority === "HIGH" ? "↑" : priority === "LOW" ? "↓" : "•";
  return <span className={`it-badge it-badge-${tone}`}><span aria-hidden="true">{glyph}</span>{priority.toLowerCase().replace(/^./, (c) => c.toUpperCase())} priority</span>;
}
