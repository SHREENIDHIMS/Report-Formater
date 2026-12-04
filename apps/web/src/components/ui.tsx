"use client";

import Link from "next/link";
import { Fragment, useEffect, useId, useRef, type ReactNode } from "react";
import type { ApiError } from "@/lib/api/errors.ts";

export function PageHeader({ kicker, title, children }: { kicker: string; title: string; children?: ReactNode }) {
  return (
    <header className="max-w-3xl space-y-2">
      <p className="it-kicker">{kicker}</p>
      <h1 className="it-page-title break-words">{title}</h1>
      {children}
    </header>
  );
}

export function Breadcrumbs({ items }: { items: readonly { href: string; label: string }[] }) {
  return (
    <nav className="!mb-1 flex flex-wrap items-center gap-2 text-sm text-muted" aria-label="Breadcrumb">
      {items.map((item, index) => (
        <Fragment key={item.href}>
          {index > 0 && <span aria-hidden="true">/</span>}
          <Link className="inline-flex min-h-11 items-center text-accent underline" href={item.href}>
            {item.label}
          </Link>
        </Fragment>
      ))}
    </nav>
  );
}

export type Tone = "ok" | "info" | "warn" | "danger" | "neutral";

/** Status is always a word and a glyph as well as a colour. */
export function Badge({ tone, glyph, children }: { tone: Tone; glyph: string; children: ReactNode }) {
  return (
    <span className={`it-badge it-badge-${tone}`}>
      <span aria-hidden="true">{glyph}</span>
      {children}
    </span>
  );
}

export function Loading({ label }: { label: string }) {
  return (
    <p className="it-card-soft text-sm text-muted" role="status">
      {label}
    </p>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="it-card-soft text-sm text-muted">{children}</p>;
}

export function Warning({ title, alert = false, children }: { title: string; alert?: boolean; children: ReactNode }) {
  return (
    <div className="it-card-soft space-y-3 text-sm" role={alert ? "alert" : undefined}>
      <Badge tone="warn" glyph="!">
        {title}
      </Badge>
      {children}
    </div>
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
    <div className="it-card-soft space-y-2 break-words text-sm" role="alert">
      <p className="font-semibold text-danger">
        <span aria-hidden="true">! </span>
        {title}
      </p>
      <p>{error.status === 401 ? "Sign-in is required, and is not available in this app yet." : error.message}</p>
      {hints.map((hint) => (
        <p key={hint}>{hint}</p>
      ))}
      {error.requestId && <p className="text-xs text-muted">Reference: {error.requestId}</p>}
      {children && <div className="flex flex-wrap gap-3 pt-2">{children}</div>}
    </div>
  );
}

/** A native modal dialog for forms: focus stays inside, Escape closes, focus returns on close. */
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
      className="it-dialog"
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
      <div className="it-dialog-body space-y-4">
        <h2 id={titleId} className="it-dialog-title">
          {title}
        </h2>
        {children}
      </div>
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
    className: string;
    "aria-describedby": string | undefined;
    "aria-invalid": true | undefined;
  }) => ReactNode;
}) {
  const id = useId();
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ");
  return (
    <div className="flex min-w-0 flex-col gap-[7px]">
      <label className="text-sm font-semibold" htmlFor={id}>
        {label}
      </label>
      {hint && (
        <p className="it-muted text-sm" id={`${id}-hint`}>
          {hint}
        </p>
      )}
      {children({ id, className: "it-field", "aria-describedby": describedBy || undefined, "aria-invalid": error ? true : undefined })}
      {error && (
        <p className="text-sm font-semibold text-danger" id={`${id}-error`} role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
