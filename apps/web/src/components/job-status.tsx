"use client";

import Link from "next/link";
import { useCallback, useEffect } from "react";
import { api } from "@/lib/api/client.ts";
import type { Job } from "@/lib/api/types.ts";
import { formatDateTime } from "@/lib/format.ts";
import { describeImportError, isActiveJob } from "@/lib/import.ts";
import { useResource } from "@/lib/useResource.ts";
import { ImportReview } from "./import-review.tsx";
import { Badge, ErrorPanel, Loading, type Tone } from "./ui.tsx";

const POLL_MS = 3000;

const SUMMARY: Record<Job["status"], { label: string; text: string; tone: Tone; glyph: string; word: string }> = {
  queued: {
    label: "Waiting for the worker",
    text: "Your file is saved and the job is waiting to be picked up. Your saved original is unchanged.",
    tone: "neutral",
    glyph: "○",
    word: "Queued",
  },
  running: {
    label: "Reading the file",
    text: "The worker is inspecting the file and recording what it finds. Your saved original is unchanged.",
    tone: "info",
    glyph: "◐",
    word: "Running",
  },
  succeeded: {
    label: "Inventory ready",
    text: "The job finished. The detected inventory is shown below.",
    tone: "ok",
    glyph: "✓",
    word: "Finished",
  },
  failed: {
    label: "The job failed",
    text: "The inventory could not be completed. Your saved original is unchanged.",
    tone: "danger",
    glyph: "!",
    word: "Failed",
  },
  cancelled: { label: "Cancelled", text: "The job was cancelled.", tone: "neutral", glyph: "○", word: "Cancelled" },
};

/**
 * Polls while the job is queued or running, then shows the stored inventory.
 * The screen never animates progress on its own; every value comes from the API.
 */
export function JobStatusPanel({ jobId, showReportLink = false }: { jobId: string; showReportLink?: boolean }) {
  const loader = useCallback((signal: AbortSignal) => api.getJob(jobId, signal), [jobId]);
  const { data: job, error, pending, reload } = useResource(jobId, loader);

  useEffect(() => {
    if (!job || pending || !isActiveJob(job.status)) return;
    const timer = window.setTimeout(reload, POLL_MS);
    return () => window.clearTimeout(timer);
  }, [job, pending, reload]);

  const documentId = job?.document_id ?? null;
  const versionId = job?.input_version_id ?? null;
  const isImport = job?.job_type === "import";
  const terminal = job?.status === "succeeded" || job?.status === "failed";

  // The profile is fetched only once the job is terminal, and only for imports.
  const profileKey = isImport && terminal && documentId && versionId ? `${documentId}:${versionId}:${job?.status}` : "";
  const profileLoader = useCallback(
    async (signal: AbortSignal) => {
      if (!documentId || !versionId) return null;
      return api.getImportProfile(documentId, versionId, signal);
    },
    [documentId, versionId],
  );
  const inventory = useResource(profileKey, profileLoader);

  const title = isImport ? "Import analysis" : "Processing job";
  const summary = job ? SUMMARY[job.status] : null;
  const failureText = job && job.status === "failed" ? describeImportError(job.error_code) ?? job.error_message : null;

  return (
    <section className="it-card space-y-4" aria-labelledby="job-heading">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="job-heading" className="it-section-title">
          {title}
        </h2>
        {summary && (
          <Badge tone={summary.tone} glyph={summary.glyph}>
            {summary.word}
          </Badge>
        )}
      </div>

      {!job && pending && <Loading label="Checking the job status…" />}
      {error && <ErrorPanel title="The job status could not be loaded" error={error} />}

      <div role="status">
        {summary && (
          <>
            <p className="font-semibold">{pending ? "Checking again…" : summary.label}</p>
            <p className="it-muted text-sm">{summary.text}</p>
          </>
        )}
      </div>

      {job && (
        <>
          {job.status === "running" && (
            <p className="flex items-center gap-3 text-sm">
              <progress
                className="flex-1 accent-primary"
                max={100}
                value={job.progress_percent ?? 0}
                aria-label="Job progress"
              />{" "}
              {job.progress_percent ?? 0}%
            </p>
          )}
          {isActiveJob(job.status) && (
            <p className="text-xs text-muted">
              This page checks the job again automatically while it is queued or running.
            </p>
          )}
          {failureText && (
            <p className="it-card-soft break-words text-sm text-danger" role="alert">
              {failureText}
            </p>
          )}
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

      {isImport && terminal && (
        <div className="space-y-4 pt-2">
          {inventory.pending && !inventory.data && <Loading label="Loading the stored inventory…" />}
          {inventory.error && <ErrorPanel title="The inventory could not be loaded" error={inventory.error} />}
          {inventory.data?.profile && <ImportReview profile={inventory.data.profile} jobStatus={inventory.data.job_status} />}
          {inventory.data && !inventory.data.profile && (
            <p className="it-card-soft text-sm text-muted">
              No inventory was stored for this version. The job status above is still accurate.
            </p>
          )}
        </div>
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
