"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type DragEvent, type FormEvent } from "react";
import { api } from "@/lib/api/client.ts";
import { ApiError, toApiError } from "@/lib/api/errors.ts";
import type { CompletedUpload, UploadMode } from "@/lib/api/types.ts";
import { checkTitle, MODE_LABELS } from "@/lib/format.ts";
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
import { ErrorPanel, Field, Loading } from "./ui.tsx";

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

function StepList({ phase, fraction }: { phase: Phase; fraction: number }) {
  if (phase.name !== "working" && phase.name !== "failed") return null;
  const current = STEPS.findIndex((step) => step.id === phase.step);
  return (
    <ol className="steps" aria-label="Upload progress">
      {STEPS.map((step, index) => {
        let state = "Waiting";
        if (index < current) state = "Done";
        if (index === current) state = phase.name === "failed" ? "Stopped" : "In progress";
        return (
          <li key={step.id} data-state={state} aria-current={index === current ? "step" : undefined}>
            <span>{step.label}</span>
            <span className="step-state">{state}</span>
            {step.id === "put" && index === current && phase.name === "working" && (
              <span className="step-progress">
                <progress max={1} value={fraction} aria-label="File sent" /> {Math.round(fraction * 100)}%
              </span>
            )}
          </li>
        );
      })}
    </ol>
  );
}

function UploadForm({ projectId }: { projectId: string }) {
  const [mode, setMode] = useState<UploadMode>("automatic");
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [titleError, setTitleError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [phase, setPhase] = useState<Phase>({ name: "editing" });
  const [fraction, setFraction] = useState(0);
  const attempt = useRef<UploadAttempt | null>(null);
  const digest = useRef<{ file: File; sha256: string } | null>(null);
  const controller = useRef<AbortController | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const outcome = useRef<HTMLDivElement>(null);

  const working = phase.name === "working";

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
          <div className="state state-success" ref={outcome} tabIndex={-1}>
            <h2>Report uploaded</h2>
            <p>
              <strong className="break">{title.trim()}</strong> was saved as version 1. No formatting has been
              applied to it.
            </p>
            <div className="actions">
              <Link className="btn btn-primary" href={`/documents/${phase.result.document_id}?job=${phase.result.job_id}`}>
                View report
              </Link>
              <button type="button" className="btn" onClick={reset}>
                Upload another report
              </button>
            </div>
          </div>
          {phase.result.warnings.length > 0 && (
            <div className="state state-warning" role="alert">
              <p className="state-title">Warnings about this file</p>
              <ul>
                {phase.result.warnings.map((code) => (
                  <li key={code}>{describeWarning(code)}</li>
                ))}
              </ul>
            </div>
          )}
          <JobStatusPanel jobId={phase.result.job_id} />
        </>
      )}

      {/* Hidden rather than removed when done, so the file input keeps its ref. */}
      <form onSubmit={submit} noValidate hidden={phase.name === "done"}>
        <fieldset disabled={working}>
          <legend>1. Choose how you want to work</legend>
          <p className="field-hint">
            For now, Automatic and Hybrid both check and save your file. Formatting and editing are not
            available yet.
          </p>
          <div className="mode-options">
            {MODES.map((option) => (
              <label className="mode-option" key={option.id} data-disabled={!option.available}>
                <input
                  type="radio"
                  name="mode"
                  value={option.id}
                  disabled={!option.available}
                  checked={mode === option.id}
                  onChange={() => {
                    if (option.id !== "manual") setMode(option.id);
                  }}
                />
                <span className="mode-option-title">{MODE_LABELS[option.id]}</span>
                <span>{option.description}</span>
                {!option.available && <span className="badge">Not yet available</span>}
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset disabled={working}>
          <legend>2. Add your Word report</legend>
          <p className="field-hint" id="file-rules">
            One .docx file, up to {formatBytes(MAX_UPLOAD_BYTES)}. Files with macros or embedded objects are
            not accepted. The file is sent to the server and safety-checked before it is saved. Keep your own
            copy.
          </p>
          <div
            className="dropzone"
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
            <label htmlFor="report-file">Drag a .docx file here, or browse for it</label>
            <input
              ref={input}
              id="report-file"
              type="file"
              accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              aria-describedby={fileError ? "file-rules file-error" : "file-rules"}
              aria-invalid={fileError ? true : undefined}
              onChange={(event) => choose(event.target.files)}
            />
            <p className="break" role="status">
              {file ? `Selected: ${file.name} (${formatBytes(file.size)})` : ""}
            </p>
          </div>
          {fileError && (
            <p className="field-error" id="file-error" role="alert">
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
                <button key="replace" type="button" className="btn btn-primary" onClick={chooseAnother}>
                  Choose another file
                </button>
              ) : (
                <button key="again" type="submit" className="btn btn-primary">
                  {recovery === "restart" ? "Start again" : "Retry"}
                </button>
              )}
              {phase.error.code === "PROJECT_ARCHIVED" && (
                <Link className="btn" href={`/projects/${projectId}`}>
                  Go to project
                </Link>
              )}
            </ErrorPanel>
          </div>
        )}

        <div className="actions">
          {phase.name !== "failed" && (
            <button key="submit" type="submit" className="btn btn-primary" aria-disabled={working}>
              {working ? "Uploading…" : "Upload report"}
            </button>
          )}
          {working && (
            <button key="cancel" type="button" className="btn" onClick={() => controller.current?.abort()}>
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
      <nav className="crumbs" aria-label="Breadcrumb">
        <Link href="/dashboard">Projects</Link>
        <span aria-hidden="true">/</span>
        <Link href={`/projects/${projectId}`}>This project</Link>
      </nav>
      <div className="page-head">
        <h1>New report</h1>
        {project && <p className="break">In project: {project.title}</p>}
      </div>

      {!project && pending && <Loading label="Loading the project…" />}
      {error && (
        <ErrorPanel title="The project could not be loaded" error={error}>
          <button type="button" className="btn" onClick={reload}>
            Try again
          </button>
        </ErrorPanel>
      )}
      {project?.status === "archived" && (
        <div className="state state-warning">
          <p>This project is archived. Restore it before adding a report.</p>
          <div className="actions">
            <Link className="btn" href={`/projects/${projectId}`}>
              Go to project
            </Link>
          </div>
        </div>
      )}
      {project?.status === "active" && <UploadForm projectId={projectId} />}
    </>
  );
}
