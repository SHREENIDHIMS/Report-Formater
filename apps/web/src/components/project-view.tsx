"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback } from "react";
import { api } from "@/lib/api/client.ts";
import { formatDateTime, MODE_LABELS } from "@/lib/format.ts";
import { useResource } from "@/lib/useResource.ts";
import { useToast } from "./feedback/FeedbackProvider.tsx";
import { ProjectActions } from "./project-actions.tsx";
import { Breadcrumbs, Empty, ErrorPanel, Loading, PageHeader, Warning } from "./ui.tsx";

export function ProjectView({ projectId }: { projectId: string }) {
  const router = useRouter();
  const toast = useToast();
  const loader = useCallback(
    async (signal: AbortSignal) => {
      const [project, documents] = await Promise.all([
        api.getProject(projectId, signal),
        api.listDocuments(projectId, signal),
      ]);
      return { project, documents: documents.items };
    },
    [projectId],
  );
  const { data, error, pending, reload } = useResource(projectId, loader);

  return (
    <>
      <Breadcrumbs items={[{ href: "/dashboard", label: "Projects" }]} />

      {!data && <PageHeader kicker="Project" title="Project" />}
      {!data && pending && <Loading label="Loading this project…" />}
      {error && (
        <ErrorPanel title="This project could not be loaded" error={error}>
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
          <div className="it-card space-y-4">
            <PageHeader kicker="Project" title={data.project.title}>
              <p className="it-muted text-sm">
                {data.project.university_code} · {data.project.status === "archived" ? "Archived" : "Active"} ·
                Updated {formatDateTime(data.project.updated_at)}
              </p>
            </PageHeader>
            <dl className="flex flex-wrap gap-x-8 gap-y-3">
              {(
                [
                  ["Course code", data.project.course_code],
                  ["Branch code", data.project.branch_code],
                  ["Scheme code", data.project.scheme_code],
                  ["Academic year", data.project.academic_year],
                ] as const
              )
                .filter(([, value]) => value)
                .map(([label, value]) => (
                  <div key={label}>
                    <dt className="text-xs text-muted">{label}</dt>
                    <dd className="break-words">{value}</dd>
                  </div>
                ))}
            </dl>
            <ProjectActions
              project={data.project}
              onChanged={(change, title) => {
                toast.success(`Project “${title}” ${change}.`);
                if (change === "deleted") {
                  router.push("/dashboard");
                  return;
                }
                reload();
              }}
            />
          </div>

          <section aria-labelledby="reports-heading" className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 id="reports-heading" className="it-section-title">Reports</h2>
              {data.project.status === "active" && (
                <Link className="it-button it-button-primary" href={`/projects/${projectId}/new`}>
                  New report
                </Link>
              )}
            </div>
            {data.project.status === "archived" && (
              <Warning title="Archived">
                <p>This project is archived. Restore it to add a report.</p>
              </Warning>
            )}
            {data.documents.length === 0 ? (
              <Empty>This project has no reports yet.</Empty>
            ) : (
              <ul className="it-card divide-y divide-border !py-2">
                {data.documents.map((report) => (
                  <li className="min-w-0 py-2.5" key={report.id}>
                    <h3 className="break-words font-medium">
                      <Link className="inline-flex min-h-11 items-center text-accent underline" href={`/documents/${report.id}`}>
                        {report.title}
                      </Link>
                    </h3>
                    <p className="text-xs text-muted">
                      {MODE_LABELS[report.mode]} · {report.head_version_id ? "Has a saved version" : "No file yet"} ·
                      Updated {formatDateTime(report.updated_at)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </>
  );
}
