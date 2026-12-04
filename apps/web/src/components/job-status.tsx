"use client";

import Link from "next/link";
import { useCallback } from "react";
import { api } from "@/lib/api/client.ts";
import type { Job } from "@/lib/api/types.ts";
import { formatDateTime } from "@/lib/format.ts";
import { useResource } from "@/lib/useResource.ts";
import { Badge, ErrorPanel, Loading, type Tone } from "./ui.tsx";

const SUMMARY: Record<Job["status"], { label: string; text: string; tone: Tone; glyph: string; word: string }> = {
  queued: {
    label: "Queued: analysis is not available yet",
    text: "Your file is saved, but nothing is analysing it. This job will stay queued until import analysis is added to the product.",
    tone: "neutral",
    glyph: "○",
    word: "Queued",
  },
  running: { label: "Running", text: "The server reports that this job is running.", tone: "info", glyph: "◐", word: "Running" },
  succeeded: { label: "Finished", text: "The job finished. Import results cannot be shown in this app yet.", tone: "ok", glyph: "✓", word: "Finished" },
  failed: { label: "Failed", text: "The job failed.", tone: "danger", glyph: "!", word: "Failed" },
  cancelled: { label: "Cancelled", text: "The job was cancelled.", tone: "neutral", glyph: "○", word: "Cancelled" },
};

/** Status is checked on request, never animated: nothing here should imply progress. */
export function JobStatusPanel({ jobId, showReportLink = false }: { jobId: string; showReportLink?: boolean }) {
  const loader = useCallback((signal: AbortSignal) => api.getJob(jobId, signal), [jobId]);
  const { data: job, error, pending, reload } = useResource(jobId, loader);

  return (
    <section className="it-card space-y-4" aria-labelledby="job-heading">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="job-heading" className="it-section-title">Import analysis</h2>
        {job && (
          <Badge tone={SUMMARY[job.status].tone} glyph={SUMMARY[job.status].glyph}>
            {SUMMARY[job.status].word}
          </Badge>
        )}
      </div>
      {!job && pending && <Loading label="Checking the job status…" />}
      {error && <ErrorPanel title="The job status could not be loaded" error={error} />}
      <div role="status">
        {job && (
          <>
            <p className="font-semibold">{pending ? "Checking again…" : SUMMARY[job.status].label}</p>
            <p className="it-muted text-sm">{SUMMARY[job.status].text}</p>
          </>
        )}
      </div>
      {job && (
        <>
          {job.status === "running" && (
            <p className="flex items-center gap-3 text-sm">
              <progress className="flex-1 accent-primary" max={100} value={job.progress_percent ?? 0} aria-label="Job progress" /> {job.progress_percent ?? 0}%
            </p>
          )}
          {job.error_message && <p className="it-card-soft break-words text-sm text-danger">{job.error_message}</p>}
          <dl className="flex flex-wrap gap-x-8 gap-y-3">
            <div className="min-w-0">
              <dt className="text-xs text-muted">Job ID</dt>
              <dd className="break-all font-mono text-xs">{job.id}</dd>
            </div>
            {job.error_code && (
              <div>
                <dt className="text-xs text-muted">Error code</dt>
                <dd className="break-all font-mono text-xs">{job.error_code}</dd>
              </div>
            )}
            <div>
              <dt className="text-xs text-muted">Created</dt>
              <dd className="text-sm">{formatDateTime(job.created_at)}</dd>
            </div>
          </dl>
        </>
      )}
      <div className="flex flex-wrap gap-3">
        <button type="button" className="it-button it-button-secondary" aria-disabled={pending} onClick={() => !pending && reload()}>
          Check status again
        </button>
        {showReportLink && job?.document_id && (
          <Link className="it-button it-button-ghost" href={`/documents/${job.document_id}?job=${job.id}`}>
            View report
          </Link>
        )}
      </div>
    </section>
  );
}
