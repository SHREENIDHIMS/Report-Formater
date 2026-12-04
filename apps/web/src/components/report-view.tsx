"use client";

import Link from "next/link";
import { useCallback } from "react";
import { api } from "@/lib/api/client.ts";
import { formatDateTime, MODE_LABELS } from "@/lib/format.ts";
import { formatBytes } from "@/lib/upload/file.ts";
import { useResource } from "@/lib/useResource.ts";
import { JobStatusPanel } from "./job-status.tsx";
import { ErrorPanel, Loading } from "./ui.tsx";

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

  return (
    <>
      <nav className="crumbs" aria-label="Breadcrumb">
        <Link href="/dashboard">Projects</Link>
        {data && (
          <>
            <span aria-hidden="true">/</span>
            <Link href={`/projects/${data.report.project_id}`}>This project</Link>
          </>
        )}
      </nav>

      <div className="page-head">
        <h1 className="break">{data ? data.report.title : "Report"}</h1>
        {data && (
          <p className="meta">
            {MODE_LABELS[data.report.mode]} mode · Updated {formatDateTime(data.report.updated_at)}
          </p>
        )}
      </div>

      {!data && pending && <Loading label="Loading this report…" />}
      {error && (
        <ErrorPanel title="This report could not be loaded" error={error}>
          <button type="button" className="btn" onClick={reload}>
            Try again
          </button>
          <Link className="btn" href="/dashboard">
            Back to projects
          </Link>
        </ErrorPanel>
      )}

      {data && (
        <>
          {shownJobId && <JobStatusPanel jobId={shownJobId} />}

          <section aria-labelledby="versions-heading">
            <div className="section-bar">
              <h2 id="versions-heading">Versions</h2>
              <button type="button" className="btn" aria-disabled={pending} onClick={() => !pending && reload()}>
                {pending ? "Refreshing…" : "Refresh"}
              </button>
            </div>
            {data.versions.length === 0 ? (
              <p className="state state-empty">No file has been saved to this report yet.</p>
            ) : (
              <ol className="card-list">
                {data.versions.map((version) => (
                  <li className="card" key={version.id}>
                    <h3>
                      Version {version.version_number}
                      {version.id === data.report.head_version_id && <span className="badge">Current</span>}
                    </h3>
                    <p className="meta">Saved {formatDateTime(version.created_at)}</p>
                    <dl className="facts">
                      <div>
                        <dt>Source</dt>
                        <dd>{version.source_kind}</dd>
                      </div>
                      <div>
                        <dt>Size</dt>
                        <dd>{formatBytes(version.size_bytes)}</dd>
                      </div>
                      <div>
                        <dt>Pages</dt>
                        <dd>{version.page_count ?? "Not counted yet"}</dd>
                      </div>
                    </dl>
                    <details>
                      <summary>File fingerprint (SHA-256)</summary>
                      <p className="mono">{version.sha256}</p>
                    </details>
                  </li>
                ))}
              </ol>
            )}
          </section>

          <p className="state state-info">
            Not available yet: import results, templates, formatting preview, editing, validation findings,
            export and payment.
          </p>
        </>
      )}
    </>
  );
}
