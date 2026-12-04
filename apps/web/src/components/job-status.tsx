"use client";

import Link from "next/link";
import { useCallback } from "react";
import { api } from "@/lib/api/client.ts";
import type { Job } from "@/lib/api/types.ts";
import { formatDateTime } from "@/lib/format.ts";
import { useResource } from "@/lib/useResource.ts";
import { ErrorPanel, Loading } from "./ui.tsx";

const SUMMARY: Record<Job["status"], { label: string; text: string }> = {
  queued: {
    label: "Queued: analysis is not available yet",
    text: "Your file is saved, but nothing is analysing it. This job will stay queued until import analysis is added to the product.",
  },
  running: { label: "Running", text: "The server reports that this job is running." },
  succeeded: { label: "Finished", text: "The job finished. Import results cannot be shown in this app yet." },
  failed: { label: "Failed", text: "The job failed." },
  cancelled: { label: "Cancelled", text: "The job was cancelled." },
};

/** Status is checked on request, never animated: nothing here should imply progress. */
export function JobStatusPanel({ jobId, showReportLink = false }: { jobId: string; showReportLink?: boolean }) {
  const loader = useCallback((signal: AbortSignal) => api.getJob(jobId, signal), [jobId]);
  const { data: job, error, pending, reload } = useResource(jobId, loader);

  return (
    <section className="panel" aria-labelledby="job-heading">
      <h2 id="job-heading">Import analysis</h2>
      {!job && pending && <Loading label="Checking the job status…" />}
      {error && <ErrorPanel title="The job status could not be loaded" error={error} />}
      <div role="status">
        {job && (
          <>
            <p className="state-title">{pending ? "Checking again…" : SUMMARY[job.status].label}</p>
            <p>{SUMMARY[job.status].text}</p>
          </>
        )}
      </div>
      {job && (
        <>
          {job.status === "running" && (
            <p>
              <progress max={100} value={job.progress_percent ?? 0} aria-label="Job progress" /> {job.progress_percent ?? 0}%
            </p>
          )}
          {job.error_message && <p className="state state-error">{job.error_message}</p>}
          <dl className="facts">
            <div>
              <dt>Job ID</dt>
              <dd className="mono">{job.id}</dd>
            </div>
            {job.error_code && (
              <div>
                <dt>Error code</dt>
                <dd className="mono">{job.error_code}</dd>
              </div>
            )}
            <div>
              <dt>Created</dt>
              <dd>{formatDateTime(job.created_at)}</dd>
            </div>
          </dl>
        </>
      )}
      <div className="actions">
        <button type="button" className="btn" aria-disabled={pending} onClick={() => !pending && reload()}>
          Check status again
        </button>
        {showReportLink && job?.document_id && (
          <Link className="btn" href={`/documents/${job.document_id}?job=${job.id}`}>
            View report
          </Link>
        )}
      </div>
    </section>
  );
}
