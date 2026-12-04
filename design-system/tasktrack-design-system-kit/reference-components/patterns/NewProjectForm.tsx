"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { send } from "../admin/send";
import { useToast } from "../feedback/FeedbackProvider";

/** Turn "Next.js, Postgres" into a tag list; the server trims, de-duplicates and enforces the limits. */
export function parseTags(text: string): string[] {
  return text.split(",").map((t) => t.trim()).filter(Boolean);
}

/** Admins, managers and mentors create a project here; the creator becomes its owner and every admin is notified. */
export function NewProjectForm() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");
  const [repoUrl, setRepoUrl] = useState("");
  const [startDate, setStartDate] = useState("");
  const [targetDate, setTargetDate] = useState("");
  const [tags, setTags] = useState("");
  const toast = useToast();
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const created = await send<{ id: string }>("POST", "/api/v1/projects", {
        name, summary, description, repoUrl, startDate, targetDate, techStack: parseTags(tags),
      });
      router.push(`/projects/${encodeURIComponent(created.id)}`);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not create the project");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="it-card space-y-4" aria-labelledby="new-project-title">
      <h2 id="new-project-title" className="it-section-title">New project</h2>
      <label className="it-field-label">Project name<input className="it-field" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} maxLength={120} /></label>
      <label className="it-field-label">Short summary (optional)<textarea className="it-field" value={summary} onChange={(e) => setSummary(e.target.value)} maxLength={1000} rows={3} placeholder="A short overview shown on the project card" /></label>
      <label className="it-field-label">Description (optional)<textarea className="it-field" value={description} onChange={(e) => setDescription(e.target.value)} maxLength={2000} rows={4} placeholder="What the project is for, who it helps, and what success looks like" /></label>
      <label className="it-field-label">GitHub repository (optional)<input className="it-field" type="url" value={repoUrl} onChange={(e) => setRepoUrl(e.target.value)} maxLength={200} placeholder="https://github.com/owner/repo" /></label>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="it-field-label">Start date (optional)<input className="it-field" type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} /></label>
        <label className="it-field-label">Target date (optional)<input className="it-field" type="date" value={targetDate} min={startDate || undefined} onChange={(e) => setTargetDate(e.target.value)} /></label>
      </div>
      <label className="it-field-label">Tech stack (optional)<input className="it-field" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="Next.js, PostgreSQL, Tailwind" aria-describedby="tags-help" /></label>
      <p id="tags-help" className="it-muted text-sm">Separate tags with commas. Up to 10.</p>
      <button type="submit" className="it-button it-button-primary" disabled={busy || name.trim().length < 2}>{busy ? "Creating…" : "Create project"}</button>
      <p className="it-muted text-sm">You become the owner and every admin is notified. Add mentors and interns on the project page afterwards.</p>
    </form>
  );
}
