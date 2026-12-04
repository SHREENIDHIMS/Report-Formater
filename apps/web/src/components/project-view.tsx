"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import { api } from "@/lib/api/client.ts";
import { formatDateTime, MODE_LABELS } from "@/lib/format.ts";
import { useResource } from "@/lib/useResource.ts";
import { ProjectActions } from "./project-actions.tsx";
import { Announcer, ErrorPanel, Loading } from "./ui.tsx";

export function ProjectView({ projectId }: { projectId: string }) {
  const router = useRouter();
  const [message, setMessage] = useState("");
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
      <nav className="crumbs" aria-label="Breadcrumb">
        <Link href="/dashboard">Projects</Link>
      </nav>

      {!data && <h1>Project</h1>}
      {!data && pending && <Loading label="Loading this project…" />}
      {error && (
        <ErrorPanel title="This project could not be loaded" error={error}>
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
          <div className="page-head">
            <h1 className="break">{data.project.title}</h1>
            <p className="meta">
              {data.project.university_code} · {data.project.status === "archived" ? "Archived" : "Active"} ·
              Updated {formatDateTime(data.project.updated_at)}
            </p>
            <dl className="facts">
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
                    <dt>{label}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
            </dl>
            <ProjectActions
              project={data.project}
              onChanged={(change, title) => {
                if (change === "deleted") {
                  router.push("/dashboard");
                  return;
                }
                setMessage(`Project “${title}” ${change}.`);
                reload();
              }}
            />
          </div>

          <Announcer message={message} />

          <section aria-labelledby="reports-heading">
            <div className="section-bar">
              <h2 id="reports-heading">Reports</h2>
              {data.project.status === "active" && (
                <Link className="btn btn-primary" href={`/projects/${projectId}/new`}>
                  New report
                </Link>
              )}
            </div>
            {data.project.status === "archived" && (
              <p className="state state-warning">This project is archived. Restore it to add a report.</p>
            )}
            {data.documents.length === 0 ? (
              <p className="state state-empty">This project has no reports yet.</p>
            ) : (
              <ul className="card-list">
                {data.documents.map((report) => (
                  <li className="card" key={report.id}>
                    <h3>
                      <Link href={`/documents/${report.id}`}>{report.title}</Link>
                    </h3>
                    <p className="meta">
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
