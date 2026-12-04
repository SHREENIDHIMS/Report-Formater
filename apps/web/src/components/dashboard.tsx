"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "@/lib/api/client.ts";
import { toApiError, type ApiError } from "@/lib/api/errors.ts";
import type { Project, ProjectCreate, ProjectStatus } from "@/lib/api/types.ts";
import { checkTitle, formatDateTime } from "@/lib/format.ts";
import { useResource } from "@/lib/useResource.ts";
import { useToast } from "./feedback/FeedbackProvider.tsx";
import { ProjectActions } from "./project-actions.tsx";
import { Badge, Empty, ErrorPanel, Field, Loading, PageHeader } from "./ui.tsx";

const PAGE_SIZE = 20;
const API_MAX_LIMIT = 100;

/** Fetches one item more than wanted, to know whether there is more to show. */
async function fetchProjects(status: ProjectStatus, wanted: number, signal: AbortSignal) {
  const rows: Project[] = [];
  while (rows.length <= wanted) {
    const limit = Math.min(API_MAX_LIMIT, wanted + 1 - rows.length);
    const { items } = await api.listProjects(status, limit, rows.length, signal);
    rows.push(...items);
    if (items.length < limit) break;
  }
  return { items: rows.slice(0, wanted), hasMore: rows.length > wanted };
}

const OPTIONAL_FIELDS = [
  { name: "course_code", label: "Course code", max: 32 },
  { name: "branch_code", label: "Branch code", max: 32 },
  { name: "scheme_code", label: "Scheme code", max: 32 },
  { name: "academic_year", label: "Academic year", max: 16 },
] as const;

function CreateProjectForm({ onCreated }: { onCreated: (project: Project) => void }) {
  const [title, setTitle] = useState("");
  const [extra, setExtra] = useState<Record<string, string>>({});
  const [titleError, setTitleError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const problem = checkTitle(title);
    setTitleError(problem);
    if (problem) {
      event.currentTarget.querySelector("input")?.focus();
      return;
    }
    const body: ProjectCreate = { title: title.trim() };
    for (const { name } of OPTIONAL_FIELDS) {
      const value = extra[name]?.trim();
      if (value) body[name] = value;
    }
    setBusy(true);
    setError(null);
    try {
      const project = await api.createProject(body);
      setTitle("");
      setExtra({});
      onCreated(project);
    } catch (caught) {
      setError(toApiError(caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="it-card space-y-4" onSubmit={submit} noValidate aria-labelledby="create-heading">
      <h2 id="create-heading" className="it-section-title">
        Create a project
      </h2>
      <Field label="Project title" error={titleError}>
        {(props) => (
          <input {...props} value={title} required maxLength={300} autoComplete="off" onChange={(event) => setTitle(event.target.value)} />
        )}
      </Field>
      <details>
        <summary className="min-h-11 cursor-pointer py-3 text-sm font-semibold text-accent">Optional course details</summary>
        <p className="it-muted mb-3 text-sm">Leave anything you are unsure of blank. Nothing is guessed for you.</p>
        <div className="grid gap-4 sm:grid-cols-2">
          {OPTIONAL_FIELDS.map(({ name, label, max }) => (
            <Field label={`${label} (optional)`} key={name}>
              {(props) => (
                <input {...props} value={extra[name] ?? ""} maxLength={max} autoComplete="off" onChange={(event) => setExtra({ ...extra, [name]: event.target.value })} />
              )}
            </Field>
          ))}
        </div>
      </details>
      {error && <ErrorPanel title="The project was not created" error={error} />}
      <button type="submit" className="it-button it-button-primary" aria-disabled={busy}>
        {busy ? "Creating…" : "Create project"}
      </button>
    </form>
  );
}

export function Dashboard() {
  const toast = useToast();
  const [status, setStatus] = useState<ProjectStatus>("active");
  const [wanted, setWanted] = useState(PAGE_SIZE);
  const listHeading = useRef<HTMLHeadingElement>(null);
  const loader = useCallback((signal: AbortSignal) => fetchProjects(status, wanted, signal), [status, wanted]);
  const { data, error, pending, reload } = useResource(status, loader);
  const focusList = useRef(false);

  // After a card leaves the list, keep keyboard focus nearby. This waits for the
  // refreshed list, by which time any confirmation dialog has closed.
  useEffect(() => {
    if (pending || !focusList.current) return;
    focusList.current = false;
    listHeading.current?.focus();
  }, [pending]);

  function show(next: ProjectStatus) {
    setStatus(next);
    setWanted(PAGE_SIZE);
  }

  return (
    <>
      <PageHeader kicker="Your workspace" title="Your projects">
        <p className="it-muted">Create a project, then add your Word report to it.</p>
      </PageHeader>

      <CreateProjectForm
        onCreated={(project) => {
          toast.success(`Project “${project.title}” created.`);
          if (status === "active") reload();
          else show("active");
        }}
      />

      <section aria-labelledby="projects-heading" className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="projects-heading" className="it-section-title" ref={listHeading} tabIndex={-1}>
            {status === "active" ? "Active projects" : "Archived projects"}
          </h2>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Show projects">
            {(["active", "archived"] as const).map((value) => (
              <button
                type="button"
                key={value}
                className={`it-button ${status === value ? "it-button-primary" : "it-button-secondary"}`}
                aria-pressed={status === value}
                onClick={() => show(value)}
              >
                {value === "active" ? "Active" : "Archived"}
              </button>
            ))}
          </div>
        </div>

        {!data && pending && <Loading label="Loading your projects…" />}
        {error && (
          <ErrorPanel title="Your projects could not be loaded" error={error}>
            <button type="button" className="it-button it-button-secondary" onClick={reload}>
              Try again
            </button>
          </ErrorPanel>
        )}
        {data && data.items.length === 0 && (
          <Empty>
            {status === "active"
              ? "You have no active projects. Create one above to get started."
              : "Nothing is archived."}
          </Empty>
        )}
        {data && data.items.length > 0 && (
          <ul className="grid gap-4" aria-busy={pending}>
            {data.items.map((project) => (
              <li className="it-card min-w-0 space-y-3" key={project.id}>
                <h3 className="break-words text-lg font-semibold">
                  <Link className="inline-flex min-h-11 items-center text-accent underline" href={`/projects/${project.id}`}>
                    {project.title}
                  </Link>
                </h3>
                <p className="flex flex-wrap items-center gap-2 text-xs text-muted">
                  {project.status === "archived" ? (
                    <Badge tone="neutral" glyph="○">Archived</Badge>
                  ) : (
                    <Badge tone="info" glyph="◐">Active</Badge>
                  )}
                  Updated {formatDateTime(project.updated_at)}
                </p>
                <ProjectActions
                  project={project}
                  onChanged={(change, title) => {
                    toast.success(`Project “${title}” ${change}.`);
                    focusList.current = change !== "renamed";
                    reload();
                  }}
                />
              </li>
            ))}
          </ul>
        )}
        {data?.hasMore && (
          <button type="button" className="it-button it-button-secondary" aria-disabled={pending} onClick={() => !pending && setWanted(wanted + PAGE_SIZE)}>
            {pending ? "Loading…" : "Show more projects"}
          </button>
        )}
      </section>
    </>
  );
}
