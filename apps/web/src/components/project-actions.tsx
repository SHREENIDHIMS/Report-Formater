"use client";

import { useState, type FormEvent } from "react";
import { api } from "@/lib/api/client.ts";
import { toApiError, type ApiError } from "@/lib/api/errors.ts";
import type { Project } from "@/lib/api/types.ts";
import { checkTitle } from "@/lib/format.ts";
import { useConfirm } from "./feedback/FeedbackProvider.tsx";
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
  const confirm = useConfirm();
  const [renaming, setRenaming] = useState(false);
  const [title, setTitle] = useState(project.title);
  const [titleError, setTitleError] = useState<string | null>(null);
  const [busy, setBusy] = useState<ProjectChange | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  async function run(change: ProjectChange, action: () => Promise<unknown>, name = project.title) {
    if (busy) return;
    setBusy(change);
    setError(null);
    try {
      await action();
      setRenaming(false);
      onChanged(change, name);
    } catch (caught) {
      setError(toApiError(caught));
    } finally {
      setBusy(null);
    }
  }

  function openRename() {
    setTitle(project.title);
    setTitleError(null);
    setError(null);
    setRenaming(true);
  }

  function rename(event: FormEvent) {
    event.preventDefault();
    const problem = checkTitle(title);
    setTitleError(problem);
    if (problem) return;
    const next = title.trim();
    void run("renamed", () => api.updateProject(project.id, { title: next }), next);
  }

  async function remove() {
    if (busy) return;
    const confirmed = await confirm({
      title: "Delete this project?",
      message: `“${project.title}” and its reports will be removed from your projects. This app cannot undo a deletion. To only put it aside, archive it instead.`,
      confirmLabel: "Delete project",
      cancelLabel: "Keep project",
      tone: "danger",
    });
    if (confirmed) void run("deleted", () => api.deleteProject(project.id));
  }

  const archived = project.status === "archived";

  return (
    <>
      <div className="flex flex-wrap gap-2" role="group" aria-label={`Actions for ${project.title}`}>
        <button type="button" className="it-button it-button-secondary" onClick={openRename}>
          Rename
        </button>
        <button
          type="button"
          className="it-button it-button-secondary"
          aria-disabled={busy !== null}
          onClick={() =>
            void run(archived ? "restored" : "archived", () =>
              api.updateProject(project.id, { status: archived ? "active" : "archived" }),
            )
          }
        >
          {busy === "archived" || busy === "restored" ? "Saving…" : archived ? "Restore" : "Archive"}
        </button>
        <button type="button" className="it-button it-button-ghost text-danger" aria-disabled={busy !== null} onClick={() => void remove()}>
          {busy === "deleted" ? "Deleting…" : "Delete"}
        </button>
      </div>

      {error && !renaming && <ErrorPanel title="The project was not changed" error={error} />}

      {renaming && (
        <Dialog title="Rename project" busy={busy !== null} onClose={() => setRenaming(false)}>
          <form onSubmit={rename} noValidate className="space-y-4">
            <Field label="Project title" error={titleError}>
              {(props) => (
                <input {...props} data-initial-focus value={title} maxLength={300} onChange={(event) => setTitle(event.target.value)} />
              )}
            </Field>
            {error && <ErrorPanel title="The name was not saved" error={error} />}
            <div className="flex flex-wrap gap-3">
              <button type="submit" className="it-button it-button-primary" disabled={busy !== null}>
                {busy ? "Saving…" : "Save name"}
              </button>
              <button type="button" className="it-button it-button-neutral" disabled={busy !== null} onClick={() => setRenaming(false)}>
                Cancel
              </button>
            </div>
          </form>
        </Dialog>
      )}
    </>
  );
}
