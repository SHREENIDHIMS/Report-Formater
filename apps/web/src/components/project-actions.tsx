"use client";

import { useState, type FormEvent } from "react";
import { api } from "@/lib/api/client.ts";
import { toApiError, type ApiError } from "@/lib/api/errors.ts";
import type { Project } from "@/lib/api/types.ts";
import { checkTitle } from "@/lib/format.ts";
import { Dialog, ErrorPanel, Field } from "./ui.tsx";

export type ProjectChange = "renamed" | "archived" | "restored" | "deleted";

/** Rename, archive/restore and delete, shared by the dashboard and the project page. */
export function ProjectActions({
  project,
  onChanged,
}: {
  project: Project;
  onChanged: (change: ProjectChange, title: string) => void;
}) {
  const [dialog, setDialog] = useState<"rename" | "delete" | null>(null);
  const [title, setTitle] = useState(project.title);
  const [titleError, setTitleError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function run(change: ProjectChange, action: () => Promise<unknown>, name = project.title) {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await action();
      setDialog(null);
      onChanged(change, name);
    } catch (caught) {
      setError(toApiError(caught));
    } finally {
      setBusy(false);
    }
  }

  function open(next: "rename" | "delete") {
    setTitle(project.title);
    setTitleError(null);
    setError(null);
    setDialog(next);
  }

  function rename(event: FormEvent) {
    event.preventDefault();
    const problem = checkTitle(title);
    setTitleError(problem);
    if (problem) return;
    const next = title.trim();
    void run("renamed", () => api.updateProject(project.id, { title: next }), next);
  }

  const archived = project.status === "archived";

  return (
    <>
      <div className="actions" role="group" aria-label={`Actions for ${project.title}`}>
        <button type="button" className="btn" onClick={() => open("rename")}>
          Rename
        </button>
        <button
          type="button"
          className="btn"
          aria-disabled={busy}
          onClick={() =>
            void run(archived ? "restored" : "archived", () =>
              api.updateProject(project.id, { status: archived ? "active" : "archived" }),
            )
          }
        >
          {busy && !dialog ? "Saving…" : archived ? "Restore" : "Archive"}
        </button>
        <button type="button" className="btn btn-danger" onClick={() => open("delete")}>
          Delete
        </button>
      </div>

      {error && !dialog && <ErrorPanel title="The project was not changed" error={error} />}

      {dialog === "rename" && (
        <Dialog title="Rename project" busy={busy} onClose={() => setDialog(null)}>
          <form onSubmit={rename} noValidate>
            <Field label="Project title" error={titleError}>
              {(props) => (
                <input {...props} data-initial-focus value={title} maxLength={300} onChange={(event) => setTitle(event.target.value)} />
              )}
            </Field>
            {error && <ErrorPanel title="The name was not saved" error={error} />}
            <div className="actions">
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? "Saving…" : "Save name"}
              </button>
              <button type="button" className="btn" disabled={busy} onClick={() => setDialog(null)}>
                Cancel
              </button>
            </div>
          </form>
        </Dialog>
      )}

      {dialog === "delete" && (
        <Dialog title="Delete this project?" busy={busy} onClose={() => setDialog(null)}>
          <p>
            <strong className="break">{project.title}</strong> and its reports will be removed from your
            projects. This app cannot undo a deletion. To only put it aside, archive it instead.
          </p>
          {error && <ErrorPanel title="The project was not deleted" error={error} />}
          <div className="actions">
            <button type="button" className="btn" data-initial-focus disabled={busy} onClick={() => setDialog(null)}>
              Keep project
            </button>
            <button
              type="button"
              className="btn btn-danger-solid"
              disabled={busy}
              onClick={() => void run("deleted", () => api.deleteProject(project.id))}
            >
              {busy ? "Deleting…" : "Delete project"}
            </button>
          </div>
        </Dialog>
      )}
    </>
  );
}
