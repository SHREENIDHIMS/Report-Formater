"use client";

import Link from "next/link";
import { useCallback } from "react";
import { api } from "@/lib/api/client.ts";
import { formatDateTime, MODE_LABELS } from "@/lib/format.ts";
import { formatBytes } from "@/lib/upload/file.ts";
import { useResource } from "@/lib/useResource.ts";
import { JobStatusPanel } from "./job-status.tsx";
import { Badge, Breadcrumbs, Empty, ErrorPanel, Loading, PageHeader } from "./ui.tsx";

export function ReportView({ documentId, jobId }: { documentId: string; jobId: string | null }) {
  const loader = useCallback(
    async (signal: AbortSignal) => {
      const [report, versions, jobs] = await Promise.all([
        api.getDocument(documentId, signal),
        api.listVersions(documentId, signal),
        api.listDocumentJobs(documentId, signal),
      ]);
      return { report, versions: versions.items, latestJobId: jobs.items[0]?.id ?? null };
    },
    [documentId],
  );
  const { data, error, pending, reload } = useResource(documentId, loader);
  const shownJobId = jobId ?? data?.latestJobId ?? null;
  const crumbs = [{ href: "/dashboard", label: "Projects" }];
  if (data) crumbs.push({ href: `/projects/${data.report.project_id}`, label: "This project" });

  return (
    <>
      <Breadcrumbs items={crumbs} />

      <PageHeader kicker="Report" title={data ? data.report.title : "Report"}>
        {data && (
          <p className="it-muted text-sm">
            {MODE_LABELS[data.report.mode]} mode · Updated {formatDateTime(data.report.updated_at)}
          </p>
        )}
      </PageHeader>

      {!data && pending && <Loading label="Loading this report…" />}
      {error && (
        <ErrorPanel title="This report could not be loaded" error={error}>
          <button type="button" className="it-button it-button-secondary" onClick={reload}>
            Try again
          </button>
          <Link className="it-button it-button-ghost" href="/dashboard">
            Back to projects
          </Link>
        </ErrorPanel>
      )}

      {data && (
        <>
          {shownJobId && <JobStatusPanel jobId={shownJobId} />}

          <section aria-labelledby="versions-heading" className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 id="versions-heading" className="it-section-title">Versions</h2>
              <button type="button" className="it-button it-button-secondary" aria-disabled={pending} onClick={() => !pending && reload()}>
                {pending ? "Refreshing…" : "Refresh"}
              </button>
            </div>
            {data.versions.length === 0 ? (
              <Empty>No file has been saved to this report yet.</Empty>
            ) : (
              <ol className="grid gap-4">
                {data.versions.map((version) => (
                  <li className="it-card min-w-0 space-y-3" key={version.id}>
                    <h3 className="flex flex-wrap items-center gap-2 font-semibold">
                      Version {version.version_number}
                      {version.id === data.report.head_version_id && <Badge tone="ok" glyph="✓">Current</Badge>}
                    </h3>
                    <p className="text-xs text-muted">Saved {formatDateTime(version.created_at)}</p>
                    <dl className="flex flex-wrap gap-x-8 gap-y-3">
                      <div>
                        <dt className="text-xs text-muted">Source</dt>
                        <dd>{version.source_kind}</dd>
                      </div>
                      <div>
                        <dt className="text-xs text-muted">Size</dt>
                        <dd className="tabular-nums">{formatBytes(version.size_bytes)}</dd>
                      </div>
                      <div>
                        <dt className="text-xs text-muted">Pages</dt>
                        <dd>{version.page_count ?? "Not counted yet"}</dd>
                      </div>
                    </dl>
                    <details>
                      <summary className="min-h-11 cursor-pointer py-3 text-sm font-semibold text-accent">File fingerprint (SHA-256)</summary>
                      <p className="break-all font-mono text-xs">{version.sha256}</p>
                    </details>
                  </li>
                ))}
              </ol>
            )}
          </section>

          <p className="it-card-soft text-sm text-muted">
            Not available yet: formatting preview, editing, validation findings, export and payment.
            The import inventory above describes what the file contains; it is not a formatting result.
          </p>
        </>
      )}
    </>
  );
}
