"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useReducer, useRef, useState, type ReactNode } from "react";
import { confirmDefaults, TOAST_MS, toastReducer, type ConfirmOptions, type ToastKind } from "./feedback-state.ts";

type ConfirmFn = (options: ConfirmOptions) => Promise<boolean>;
interface ToastApi {
  success: (message: string) => void;
  error: (message: string) => void;
  info: (message: string) => void;
}
interface FeedbackApi {
  confirm: ConfirmFn;
  toast: ToastApi;
}

/** Toast ids only need to be unique within the page, so a module counter is enough. */
let nextToastId = 1;

const FeedbackContext = createContext<FeedbackApi | null>(null);

/**
 * Ask "are you sure?" with the app's own card instead of the browser pop-up. Resolves true when the person confirms,
 * false on Cancel, Escape or a click outside the card.
 *   if (!(await confirm({ title: "Remove question 3?", confirmLabel: "Remove", tone: "danger" }))) return;
 */
export function useConfirm(): ConfirmFn {
  const api = useContext(FeedbackContext);
  // Without a provider (a unit test, a story) fall back to the browser's own pop-up rather than failing.
  return api?.confirm ?? (async (o) => (typeof window !== "undefined" ? window.confirm([o.title, o.message].filter(Boolean).join("\n")) : false));
}

/** Small pop-up messages for the result of an action: toast.success("Saved."), toast.error(errorText(e)). */
export function useToast(): ToastApi {
  const api = useContext(FeedbackContext);
  return api?.toast ?? { success: () => undefined, error: () => undefined, info: () => undefined };
}

interface PendingConfirm {
  options: ConfirmOptions;
  resolve: (ok: boolean) => void;
}

export function FeedbackProvider({ children }: { children: ReactNode }) {
  const [toasts, dispatch] = useReducer(toastReducer, []);
  const [pending, setPending] = useState<PendingConfirm | null>(null);
  const pendingRef = useRef<PendingConfirm | null>(null);

  const confirm = useCallback<ConfirmFn>(
    (options) =>
      new Promise<boolean>((resolve) => {
        // A second question while one is open cancels the first.
        pendingRef.current?.resolve(false);
        const next = { options, resolve };
        pendingRef.current = next;
        setPending(next);
      }),
    [],
  );

  const settle = useCallback((ok: boolean) => {
    const current = pendingRef.current;
    if (!current) return;
    pendingRef.current = null;
    setPending(null);
    current.resolve(ok);
  }, []);

  const toast = useMemo<ToastApi>(() => {
    const add = (kind: ToastKind) => (message: string) => dispatch({ type: "add", toast: { id: nextToastId++, kind, message } });
    return { success: add("success"), error: add("error"), info: add("info") };
  }, []);

  const api = useMemo<FeedbackApi>(() => ({ confirm, toast }), [confirm, toast]);

  return (
    <FeedbackContext.Provider value={api}>
      {children}
      {pending && <ConfirmCard key={pending.options.title} options={pending.options} onSettle={settle} />}
      <div className="it-toast-region" role="region" aria-label="Notifications">
        {toasts.map((t) => (
          <ToastCard key={t.id} id={t.id} kind={t.kind} message={t.message} onDismiss={(id) => dispatch({ type: "dismiss", id })} />
        ))}
      </div>
    </FeedbackContext.Provider>
  );
}

function ConfirmCard({ options, onSettle }: { options: ConfirmOptions; onSettle: (ok: boolean) => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const { confirmLabel, cancelLabel, tone } = { ...confirmDefaults, ...stripUndefined(options) };

  useEffect(() => {
    const dialog = ref.current;
    if (dialog && !dialog.open) dialog.showModal();
  }, []);

  // Closing the native dialog first puts focus back on the button that opened it; then the card is removed.
  const finish = (ok: boolean) => {
    ref.current?.close();
    onSettle(ok);
  };

  return (
    <dialog
      ref={ref}
      className="it-dialog"
      aria-labelledby="it-dialog-title"
      aria-describedby={options.message ? "it-dialog-message" : undefined}
      // Escape: the browser fires "cancel" then closes; treat both as a plain Cancel.
      onCancel={(event) => {
        event.preventDefault();
        finish(false);
      }}
      // A click on the dimmed area outside the card (the click lands on the dialog element itself) cancels.
      onClick={(event) => {
        if (event.target === event.currentTarget) finish(false);
      }}
    >
      <div className="it-dialog-body">
        <h2 id="it-dialog-title" className="it-dialog-title">{options.title}</h2>
        {options.message && <p id="it-dialog-message" className="it-dialog-message">{options.message}</p>}
        <div className="it-dialog-actions">
          <button type="button" className="it-button it-button-neutral" autoFocus={tone === "danger"} onClick={() => finish(false)}>{cancelLabel}</button>
          <button type="button" className={`it-button ${tone === "danger" ? "it-button-danger" : "it-button-primary"}`} autoFocus={tone !== "danger"} onClick={() => finish(true)}>{confirmLabel}</button>
        </div>
      </div>
    </dialog>
  );
}

const stripUndefined = <T extends object>(o: T): Partial<T> => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined)) as Partial<T>;

function ToastCard({ id, kind, message, onDismiss }: { id: number; kind: ToastKind; message: string; onDismiss: (id: number) => void }) {
  const [paused, setPaused] = useState(false);
  const ms = TOAST_MS[kind];

  useEffect(() => {
    if (ms === null || paused) return;
    const timer = window.setTimeout(() => onDismiss(id), ms);
    return () => window.clearTimeout(timer);
  }, [id, ms, paused, onDismiss]);

  return (
    <div
      className={`it-toast it-toast-${kind}`}
      role={kind === "error" ? "alert" : "status"}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <span className="it-toast-icon" aria-hidden="true">{kind === "success" ? "✓" : kind === "error" ? "!" : "i"}</span>
      <p className="it-toast-text">{message}</p>
      <button type="button" className="it-toast-close" aria-label="Dismiss notification" onClick={() => onDismiss(id)}>×</button>
    </div>
  );
}
