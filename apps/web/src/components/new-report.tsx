"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type DragEvent, type FormEvent } from "react";
import { api } from "@/lib/api/client.ts";
import { ApiError, toApiError } from "@/lib/api/errors.ts";
import type { CompletedUpload, Project, TemplateSummary, UploadMode } from "@/lib/api/types.ts";
import { checkTitle, MODE_LABELS } from "@/lib/format.ts";
import { templateGate, templateStatusLabel } from "@/lib/templates.ts";
import { checkFile, formatBytes, MAX_UPLOAD_BYTES, sha256Hex } from "@/lib/upload/file.ts";
import {
  attemptFor,
  describeWarning,
  explainError,
  recoveryFor,
  runUpload,
  type UploadAttempt,
  type UploadStep,
} from "@/lib/upload/flow.ts";
import { useResource } from "@/lib/useResource.ts";
import { JobStatusPanel } from "./job-status.tsx";
import { TemplatePicker } from "./template-picker.tsx";
import { Badge, Breadcrumbs, ErrorPanel, Field, Loading, PageHeader, Warning } from "./ui.tsx";

type Step = "hash" | UploadStep;

type Phase =
  | { name: "editing" }
  | { name: "working"; step: Step }
  | { name: "failed"; error: ApiError; step: Step }
  | { name: "done"; result: CompletedUpload };

const STEPS: readonly { id: Step; label: string }[] = [
  { id: "hash", label: "Prepare a file fingerprint on this device" },
  { id: "initiate", label: "Register the upload" },
  { id: "put", label: "Send the file" },
  { id: "complete", label: "Check the file and save the report" },
];

const MODES = [
  { id: "automatic", description: "I already have a Word report and want it formatted.", available: true },
  { id: "hybrid", description: "I want my report formatted, then to edit it.", available: true },
  { id: "manual", description: "I want to start a new report from scratch.", available: false },
] as const;

const defaultTitle = (fileName: string) => fileName.replace(/\.docx$/i, "").trim().slice(0, 300);

const STEP_BADGE: Record<string, { tone: "ok" | "info" | "danger" | "neutral"; glyph: string }> = {
  Done: { tone: "ok", glyph: "✓" },
  "In progress": { tone: "info", glyph: "◐" },
  Stopped: { tone: "danger", glyph: "!" },
  Waiting: { tone: "neutral", glyph: "○" },
};

function StepList({ phase, fraction }: { phase: Phase; fraction: number }) {
  if (phase.name !== "working" && phase.name !== "failed") return null;
  const current = STEPS.findIndex((step) => step.id === phase.step);
  return (
    <ol className="it-card divide-y divide-border !py-2" aria-label="Upload progress">
      {STEPS.map((step, index) => {
        let state = "Waiting";
        if (index < current) state = "Done";
        if (index === current) state = phase.name === "failed" ? "Stopped" : "In progress";
        return (
          <li key={step.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm" aria-current={index === current ? "step" : undefined}>
            <span>{step.label}</span>
            <Badge tone={STEP_BADGE[state].tone} glyph={STEP_BADGE[state].glyph}>{state}</Badge>
            {step.id === "put" && index === current && phase.name === "working" && (
              <span className="flex basis-full items-center gap-3 tabular-nums">
                <progress className="flex-1 accent-primary" max={1} value={fraction} aria-label="File sent" /> {Math.round(fraction * 100)}%
              </span>
            )}
          </li>
        );
      })}
    </ol>
  );
}

function UploadForm({ project }: { project: Project }) {
  const projectId = project.id;
  const [mode, setMode] = useState<UploadMode>("automatic");
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [titleError, setTitleError] = useState<string | null>(null);
  const [selectedTemplateId, setSelectedTemplateId] = useState<string | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [templateError, setTemplateError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [phase, setPhase] = useState<Phase>({ name: "editing" });
  const [fraction, setFraction] = useState(0);
  const attempt = useRef<UploadAttempt | null>(null);
  const digest = useRef<{ file: File; sha256: string } | null>(null);
  const controller = useRef<AbortController | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const outcome = useRef<HTMLDivElement>(null);

  const working = phase.name === "working";

  const templateKey = `${project.university_code}:${project.course_code ?? ""}:${project.report_type}`;
  const templateLoader = useCallback(
    (signal: AbortSignal) =>
      api.listTemplates(
        {
          university: project.university_code,
          course: project.course_code ?? undefined,
          report_type: project.report_type,
        },
        signal,
      ),
    [project.university_code, project.course_code, project.report_type],
  );
  const templateList = useResource(templateKey, templateLoader);
  const templates = templateList.data;
  const selectedTemplate =
    templates?.find((template) => template.id === selectedTemplateId) ?? null;
  const gate = templateGate({ templates, selected: selectedTemplate, confirmed });

  function selectTemplate(template: TemplateSummary) {
    setSelectedTemplateId(template.id);
    // A different template needs its own confirmation.
    setConfirmed(false);
    setTemplateError(null);
  }

  useEffect(() => () => controller.current?.abort(), []);

  // A file dropped just outside the target must not navigate away from the form.
  useEffect(() => {
    const block = (event: Event) => event.preventDefault();
    window.addEventListener("dragover", block);
    window.addEventListener("drop", block);
    return () => {
      window.removeEventListener("dragover", block);
      window.removeEventListener("drop", block);
    };
  }, []);

  useEffect(() => {
    if (!working) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [working]);

  useEffect(() => {
    if (phase.name === "failed" || phase.name === "done") outcome.current?.focus();
  }, [phase]);

  function choose(files: FileList | null) {
    if (working || !files || files.length === 0) return;
    // A newly chosen file is a new upload, with new idempotency keys.
    attempt.current = null;
    digest.current = null;
    setPhase({ name: "editing" });
    const next = files[0];
    const problem = files.length > 1 ? "Choose one file at a time." : checkFile(next);
    setFileError(problem);
    setFile(problem ? null : next);
    if (!problem) {
      setTitle(defaultTitle(next.name));
      setTitleError(null);
    }
  }

  function drop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    choose(event.dataTransfer.files);
  }

  async function upload() {
    if (!file) {
      setFileError((existing) => existing ?? "Choose your .docx report first.");
      input.current?.focus();
      return;
    }
    const problem = checkTitle(title);
    setTitleError(problem);
    if (problem) return;
    if (gate !== null) {
      setTemplateError(gate);
      return;
    }
    setTemplateError(null);

    const abort = new AbortController();
    controller.current = abort;
    let step: Step = "hash";
    const advance = (next: Step) => {
      step = next;
      setPhase({ name: "working", step: next });
    };
    advance("hash");
    try {
      if (!globalThis.crypto?.subtle) {
        throw new ApiError(0, "INSECURE_CONTEXT", "This browser can only prepare uploads over HTTPS or on localhost.");
      }
      if (digest.current?.file !== file) {
        let bytes: ArrayBuffer;
        try {
          bytes = await file.arrayBuffer();
        } catch {
          throw new ApiError(0, "FILE_UNREADABLE", "The file could not be read. It may have moved or changed. Choose it again.");
        }
        digest.current = { file, sha256: await sha256Hex(bytes) };
      }
      abort.signal.throwIfAborted();
      const body = {
        project_id: projectId,
        file_name: file.name,
        size_bytes: file.size,
        sha256: digest.current.sha256,
        mode,
        title: title.trim(),
        template_version_id: selectedTemplate?.latest_version.id ?? null,
      };
      attempt.current = attemptFor(attempt.current, body);
      const result = await runUpload({
        api,
        attempt: attempt.current,
        body,
        file,
        onStep: advance,
        onProgress: setFraction,
        signal: abort.signal,
      });
      setPhase({ name: "done", result });
    } catch (caught) {
      const error = abort.signal.aborted
        ? new ApiError(0, "UPLOAD_CANCELLED", "The upload was cancelled. Retry to continue it.")
        : toApiError(caught);
      if (recoveryFor(error.code) !== "retry") attempt.current = null;
      setPhase({ name: "failed", error, step });
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!working) void upload();
  }

  function reset() {
    attempt.current = null;
    digest.current = null;
    setFile(null);
    setTitle("");
    setFileError(null);
    setTitleError(null);
    setTemplateError(null);
    setPhase({ name: "editing" });
    if (input.current) input.current.value = "";
  }

  function chooseAnother() {
    reset();
    input.current?.click();
  }

  let announcement = "";
  if (phase.name === "working") {
    announcement = `${STEPS.find((step) => step.id === phase.step)?.label}: in progress.`;
  } else if (phase.name === "done") {
    announcement = "Report uploaded.";
  }

  const recovery = phase.name === "failed" ? recoveryFor(phase.error.code) : null;

  return (
    <>
      <p className="sr-only" role="status">
        {announcement}
      </p>

      {phase.name === "done" && (
        <>
          <div className="it-card space-y-3" ref={outcome} tabIndex={-1}>
            <Badge tone="ok" glyph="✓">Saved</Badge>
            <h2 className="it-section-title">Report uploaded</h2>
            <p>
              <strong className="break-words">{title.trim()}</strong> was saved as version 1. No formatting has been
              applied to it. A background check records what the file contains; it does not change your file.
            </p>
            {selectedTemplate && (
              <p className="it-muted text-sm">
                Template recorded: {selectedTemplate.display_name} (version{" "}
                {selectedTemplate.latest_version.version},{" "}
                {templateStatusLabel(selectedTemplate.latest_version.status)}).
              </p>
            )}
            <div className="flex flex-wrap gap-3">
              <Link className="it-button it-button-primary" href={`/documents/${phase.result.document_id}?job=${phase.result.job_id}`}>
                View report
              </Link>
              <button type="button" className="it-button it-button-secondary" onClick={reset}>
                Upload another report
              </button>
            </div>
          </div>
          {phase.result.warnings.length > 0 && (
            <Warning title="Warnings about this file" alert>
              <ul className="list-disc pl-5">
                {phase.result.warnings.map((code) => (
                  <li key={code}>{describeWarning(code)}</li>
                ))}
              </ul>
            </Warning>
          )}
          <JobStatusPanel jobId={phase.result.job_id} />
        </>
      )}

      {/* Hidden rather than removed when done, so the file input keeps its ref. */}
      <form className="space-y-8" onSubmit={submit} noValidate hidden={phase.name === "done"}>
        <fieldset className="min-w-0 space-y-3" disabled={working}>
          <legend className="it-section-title mb-3">1. Choose how you want to work</legend>
          <p className="it-muted text-sm">
            For now, Automatic and Hybrid both check and save your file. Formatting and editing are not
            available yet, so the template you choose is recorded but not applied.
          </p>
          <div className="grid gap-4 md:grid-cols-3">
            {MODES.map((option) => (
              <label
                className="flex cursor-pointer flex-col items-start gap-2 rounded-card border border-border bg-surface p-4 text-sm has-[:checked]:border-accent has-[:checked]:bg-tint has-[:checked]:text-on-tint has-[:disabled]:cursor-not-allowed has-[:disabled]:bg-surface-2"
                key={option.id}
              >
                <input
                  className="size-5 accent-primary"
                  type="radio"
                  name="mode"
                  value={option.id}
                  disabled={!option.available}
                  checked={mode === option.id}
                  onChange={() => {
                    if (option.id !== "manual") setMode(option.id);
                  }}
                />
                <span className="text-lg font-semibold">{MODE_LABELS[option.id]}</span>
                <span>{option.description}</span>
                {!option.available && <Badge tone="warn" glyph="○">Not yet available</Badge>}
              </label>
            ))}
          </div>
        </fieldset>

        <TemplatePicker
          templates={templates}
          pending={templateList.pending}
          error={templateList.error}
          reload={templateList.reload}
          selected={selectedTemplate}
          onSelect={selectTemplate}
          confirmed={confirmed}
          onConfirmChange={(next) => {
            setConfirmed(next);
            setTemplateError(null);
          }}
          disabled={working}
        />

        {templateError && (
          <p className="text-sm font-semibold text-danger" role="alert">
            {templateError}
          </p>
        )}

        <fieldset className="min-w-0 space-y-3" disabled={working}>
          <legend className="it-section-title mb-3">3. Add your Word report</legend>
          <p className="it-muted text-sm" id="file-rules">
            One .docx file, up to {formatBytes(MAX_UPLOAD_BYTES)}. Files with macros or embedded objects are
            not accepted. The file is sent to the server and safety-checked before it is saved. Keep your own
            copy.
          </p>
          <div
            className="space-y-3 rounded-card border-2 border-dashed border-input-border bg-surface p-5 text-center data-[dragging=true]:border-solid data-[dragging=true]:border-accent data-[dragging=true]:bg-tint data-[dragging=true]:text-on-tint"
            data-dragging={dragging}
            onDragOver={(event) => {
              event.preventDefault();
              if (!working) setDragging(true);
            }}
            onDragLeave={(event) => {
              if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDragging(false);
            }}
            onDrop={drop}
          >
            <label className="block text-sm font-semibold" htmlFor="report-file">Drag a .docx file here, or browse for it</label>
            <input
              ref={input}
              id="report-file"
              className="mx-auto block min-h-11 w-full max-w-sm text-sm file:mr-3 file:min-h-11 file:cursor-pointer file:rounded-full file:border-0 file:bg-secondary file:px-4 file:font-semibold file:text-secondary-contrast"
              type="file"
              accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              aria-describedby={fileError ? "file-rules file-error" : "file-rules"}
              aria-invalid={fileError ? true : undefined}
              onChange={(event) => choose(event.target.files)}
            />
            <p className="break-all text-sm" role="status">
              {file ? `Selected: ${file.name} (${formatBytes(file.size)})` : ""}
            </p>
          </div>
          {fileError && (
            <p className="text-sm font-semibold text-danger" id="file-error" role="alert">
              {fileError}
            </p>
          )}
          <Field label="Report title" error={titleError}>
            {(props) => (
              <input {...props} value={title} maxLength={300} autoComplete="off" onChange={(event) => setTitle(event.target.value)} />
            )}
          </Field>
        </fieldset>

        <StepList phase={phase} fraction={fraction} />

        {phase.name === "failed" && (
          <div ref={outcome} tabIndex={-1}>
            <ErrorPanel
              title={phase.error.code === "UPLOAD_CANCELLED" ? "Upload cancelled" : "The upload did not finish"}
              error={phase.error}
              hints={explainError(phase.error)}
            >
              {recovery === "replace" ? (
                <button key="replace" type="button" className="it-button it-button-primary" onClick={chooseAnother}>
                  Choose another file
                </button>
              ) : (
                <button key="again" type="submit" className="it-button it-button-primary">
                  {recovery === "restart" ? "Start again" : "Retry"}
                </button>
              )}
              {phase.error.code === "PROJECT_ARCHIVED" && (
                <Link className="it-button it-button-ghost" href={`/projects/${projectId}`}>
                  Go to project
                </Link>
              )}
            </ErrorPanel>
          </div>
        )}

        <div className="flex flex-wrap gap-3">
          {phase.name !== "failed" && (
            <button
              key="submit"
              type="submit"
              className="it-button it-button-primary"
              aria-disabled={working || gate !== null}
            >
              {working ? "Uploading…" : "Upload report"}
            </button>
          )}
          {working && (
            <button key="cancel" type="button" className="it-button it-button-secondary" onClick={() => controller.current?.abort()}>
              Cancel upload
            </button>
          )}
        </div>
      </form>
    </>
  );
}

export function NewReport({ projectId }: { projectId: string }) {
  const loader = useCallback((signal: AbortSignal) => api.getProject(projectId, signal), [projectId]);
  const { data: project, error, pending, reload } = useResource(projectId, loader);

  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/dashboard", label: "Projects" },
          { href: `/projects/${projectId}`, label: "This project" },
        ]}
      />
      <PageHeader kicker="Upload" title="New report">
        {project && <p className="it-muted break-words">In project: {project.title}</p>}
      </PageHeader>

      {!project && pending && <Loading label="Loading the project…" />}
      {error && (
        <ErrorPanel title="The project could not be loaded" error={error}>
          <button type="button" className="it-button it-button-secondary" onClick={reload}>
            Try again
          </button>
        </ErrorPanel>
      )}
      {project?.status === "archived" && (
        <Warning title="Archived">
          <p>This project is archived. Restore it before adding a report.</p>
          <Link className="it-button it-button-secondary" href={`/projects/${projectId}`}>
            Go to project
          </Link>
        </Warning>
      )}
      {project && project.status === "active" && <UploadForm project={project} />}
    </>
  );
}
