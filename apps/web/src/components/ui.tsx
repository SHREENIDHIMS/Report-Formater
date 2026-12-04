"use client";

import { useEffect, useId, useRef, type ReactNode } from "react";
import type { ApiError } from "@/lib/api/errors.ts";

export function Loading({ label }: { label: string }) {
  return (
    <p className="state state-loading" role="status">
      {label}
    </p>
  );
}

export function ErrorPanel({
  title,
  error,
  hints = [],
  children,
}: {
  title: string;
  error: ApiError;
  hints?: string[];
  children?: ReactNode;
}) {
  return (
    <div className="state state-error" role="alert">
      <p className="state-title">
        <span aria-hidden="true">! </span>
        {title}
      </p>
      <p>{error.status === 401 ? "Sign-in is required, and is not available in this app yet." : error.message}</p>
      {hints.map((hint) => (
        <p key={hint}>{hint}</p>
      ))}
      {error.requestId && <p className="state-reference">Reference: {error.requestId}</p>}
      {children && <div className="actions">{children}</div>}
    </div>
  );
}

/** Always mounted, so that screen readers hear each change to its text. */
export function Announcer({ message }: { message: string }) {
  return (
    <p className={message ? "announcer" : "sr-only"} role="status">
      {message}
    </p>
  );
}

/** A native modal dialog: focus stays inside, Escape closes, focus returns on close. */
export function Dialog({
  title,
  busy,
  onClose,
  children,
}: {
  title: string;
  busy: boolean;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = ref.current;
    const opener = document.activeElement as HTMLElement | null;
    if (dialog && !dialog.open) dialog.showModal();
    // Start on the safe or primary control chosen by the caller.
    dialog?.querySelector<HTMLElement>("[data-initial-focus]")?.focus();
    return () => {
      dialog?.close();
      if (opener?.isConnected) opener.focus();
    };
  }, []);

  return (
    <dialog
      ref={ref}
      className="dialog"
      aria-labelledby={titleId}
      // A browser may force the dialog shut despite onCancel; keep state in step.
      onClose={() => {
        if (!ref.current?.open) onClose();
      }}
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) onClose();
      }}
    >
      <h2 id={titleId}>{title}</h2>
      {children}
    </dialog>
  );
}

export function Field({
  label,
  hint,
  error,
  children,
}: {
  label: string;
  hint?: string;
  error?: string | null;
  children: (props: {
    id: string;
    "aria-describedby": string | undefined;
    "aria-invalid": true | undefined;
  }) => ReactNode;
}) {
  const id = useId();
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ");
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {hint && (
        <p className="field-hint" id={`${id}-hint`}>
          {hint}
        </p>
      )}
      {children({ id, "aria-describedby": describedBy || undefined, "aria-invalid": error ? true : undefined })}
      {error && (
        <p className="field-error" id={`${id}-error`} role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
