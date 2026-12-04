import Link from "next/link";
import { dueBucket, dueText, summarySentence } from "../../server/dashboard/rules";
import type { DashboardDTO, DashboardTask } from "../../server/dashboard/service";

function Stat({ href, label, value, hint, tone }: { href: string; label: string; value: number; hint?: string; tone?: "warn" | "ok" }) {
  const hot = tone === "warn" && value > 0;
  return (
    <Link href={href} className="it-card flex flex-col gap-1 transition-colors hover:bg-surface-2 focus-visible:bg-surface-2">
      <span className="it-muted text-sm font-medium">{label}</span>
      <span className={`text-3xl font-semibold tracking-tight ${hot ? "text-warn" : tone === "ok" && value > 0 ? "text-ok" : ""}`}>{value}</span>
      {hint && <span className="it-muted text-xs">{hint}</span>}
    </Link>
  );
}

function TaskRows({ tasks, today, weekEnd, showWho }: { tasks: DashboardTask[]; today: string; weekEnd: string; showWho?: boolean }) {
  return (
    <ul className="divide-y divide-border" aria-label="Tasks">
      {tasks.map((t) => {
        const bucket = dueBucket(t.dueDate, today, weekEnd);
        return (
          <li key={t.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
            <div className="min-w-0">
              <Link href={`/tasks/${encodeURIComponent(t.id)}`} className="block truncate font-medium hover:underline">{t.title}</Link>
              <span className="it-muted text-xs">{t.projectName}{showWho && t.assigneeName ? ` · ${t.assigneeName}` : ""}</span>
            </div>
            <span className={`it-badge ${bucket === "overdue" ? "it-badge-danger" : bucket === "today" ? "it-badge-warn" : "it-badge-neutral"}`}>{dueText(t.dueDate, today, weekEnd)}</span>
          </li>
        );
      })}
    </ul>
  );
}

const when = (iso: string) => new Date(iso).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

export function DashboardView({ data, name }: { data: DashboardDTO; name: string }) {
  const { mine, team } = data;
  return (
    <div className="space-y-8">
      <header className="max-w-3xl space-y-2">
        <p className="it-kicker">Your workspace</p>
        <h1 className="it-page-title">Hello, {name.split(" ")[0]}.</h1>
        <p className="it-muted text-base">{summarySentence({ mine: { overdue: mine.overdue, open: mine.open, awaitingReview: mine.awaitingReview, changesRequested: mine.changesRequested }, teamAwaitingReview: team ? team.awaitingReview : null })}</p>
      </header>

      <section aria-labelledby="mine-title" className="space-y-3">
        <h2 id="mine-title" className="it-section-title">My work</h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <Stat href="/tasks" label="Open tasks" value={mine.open} hint={`${mine.dueThisWeek} due this week`} />
          <Stat href="/tasks?due=overdue" label="Overdue" value={mine.overdue} tone="warn" hint="Past the due date, not finished" />
          <Stat href="/tasks?status=CHANGES_REQUESTED" label="Changes requested" value={mine.changesRequested} tone="warn" hint="A reviewer asked for more" />
          <Stat href="/tasks?status=SUBMITTED" label="Awaiting review" value={mine.awaitingReview} hint={`${mine.verifiedThisWeek} verified this week`} tone={undefined} />
        </div>
      </section>

      {team && (
        <section aria-labelledby="team-title" className="space-y-3">
          <h2 id="team-title" className="it-section-title">Awaiting your action</h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat href="/review" label="Submissions to review" value={team.awaitingReview} tone="warn" hint="Submitted, not yet decided" />
            <Stat href="/assessments" label="Attempts to grade" value={team.attemptsToGrade} tone="warn" hint="Submitted, no published result" />
            <Stat href="/reviews" label="Reviews in draft" value={team.reviewDrafts} hint="Yours, not published yet" />
            <Stat href="/projects" label="Overdue in your projects" value={team.overdue} tone="warn" hint={`${team.blocked} blocked · ${team.verifiedThisWeek} verified this week`} />
          </div>
          {team.waiting.length > 0 && (
            <div className="it-card space-y-2">
              <h3 className="font-semibold">Waiting longest for a decision</h3>
              <TaskRows tasks={team.waiting} today={data.today} weekEnd={data.weekEnd} showWho />
              <Link href="/review" className="it-button it-button-secondary">Open the review queue</Link>
            </div>
          )}
        </section>
      )}

      <section aria-labelledby="up-title" className="grid gap-4 lg:grid-cols-2">
        <div className="it-card space-y-2">
          <h2 id="up-title" className="it-section-title">Upcoming deadlines</h2>
          {data.upcoming.length === 0 ? <p className="it-muted">No open tasks assigned to you.</p> : <TaskRows tasks={data.upcoming} today={data.today} weekEnd={data.weekEnd} />}
          <Link href="/tasks" className="it-button it-button-ghost">All my tasks</Link>
        </div>
        <div className="it-card space-y-3">
          <h2 className="it-section-title">Assessments and feedback</h2>
          {data.assessmentsToTake.length === 0 ? (
            <p className="it-muted">No assessment is waiting for you.</p>
          ) : (
            <ul className="divide-y divide-border" aria-label="Assessments to take">
              {data.assessmentsToTake.map((a) => (
                <li key={a.id} className="py-2.5">
                  <Link href={`/assessments/${encodeURIComponent(a.id)}`} className="font-medium hover:underline">{a.title}</Link>
                  <p className="it-muted text-xs">{a.status === "OPEN" ? "Open now, closes" : "Opens"} {when(a.status === "OPEN" ? a.endAt : a.startAt)}</p>
                </li>
              ))}
            </ul>
          )}
          <div className="flex flex-wrap gap-2">
            <Link href="/reviews" className="it-button it-button-secondary">{data.reviewsToRead > 0 ? `${data.reviewsToRead} review${data.reviewsToRead === 1 ? "" : "s"} to read` : "Weekly reviews"}</Link>
            <Link href="/inbox" className="it-button it-button-ghost">{data.unreadNotifications > 0 ? `Inbox (${data.unreadNotifications} unread)` : "Inbox"}</Link>
          </div>
        </div>
      </section>
    </div>
  );
}
