import Link from "next/link";

type Flat = Record<string, string | undefined>;
const CHIPS = [
  { label: "All", query: "", match: (s: Flat) => !s.due && !s.status },
  { label: "Today", query: "due=today", match: (s: Flat) => s.due === "today" && !s.status },
  { label: "Overdue", query: "due=overdue", match: (s: Flat) => s.due === "overdue" && !s.status },
  { label: "Awaiting review", query: "status=SUBMITTED", match: (s: Flat) => s.status === "SUBMITTED" && !s.due },
  { label: "Blocked", query: "status=BLOCKED", match: (s: Flat) => s.status === "BLOCKED" && !s.due },
  { label: "Changes requested", query: "status=CHANGES_REQUESTED", match: (s: Flat) => s.status === "CHANGES_REQUESTED" && !s.due },
];

/** One-click shortcuts for the views people ask for most; the full filter form stays below. `team` keeps the staff "my interns" view. */
export function QuickFilters({ search, team = false }: { search: Record<string, string | string[] | undefined>; team?: boolean }) {
  const pick = (key: string) => (typeof search[key] === "string" && search[key] ? (search[key] as string) : undefined);
  const flat: Flat = { due: pick("due"), status: pick("status") };
  const extra = ["q", "priority", "kind", "topic"].some((key) => pick(key));
  return (
    <nav aria-label="Quick filters" className="flex flex-wrap gap-2">
      {CHIPS.map((c) => {
        const active = c.match(flat) && !(c.label === "All" && extra);
        const params = [c.query, team ? "scope=team" : ""].filter(Boolean).join("&");
        return (
          <Link key={c.label} href={params ? `/tasks?${params}` : "/tasks"} aria-current={active ? "page" : undefined} className={`it-button ${active ? "it-button-primary" : "it-button-secondary"}`}>
            {c.label}
          </Link>
        );
      })}
    </nav>
  );
}
