// Pure toast-queue logic (no React, no DOM) so it can be unit-tested directly.
// Rules: at most MAX_TOASTS visible (the oldest drops first), an identical message that is already showing is not
// stacked again (it is refreshed instead), successes disappear by themselves, errors stay until dismissed.

export type ToastKind = "success" | "error" | "info";

export interface Toast {
  id: number;
  kind: ToastKind;
  message: string;
}

export const MAX_TOASTS = 4;
/** How long a toast stays before it goes away on its own; null = stays until the person dismisses it. */
export const TOAST_MS: Record<ToastKind, number | null> = { success: 5000, info: 6000, error: null };

export type ToastAction = { type: "add"; toast: Toast } | { type: "dismiss"; id: number };

export function toastReducer(state: readonly Toast[], action: ToastAction): Toast[] {
  if (action.type === "dismiss") return state.filter((t) => t.id !== action.id);
  const { toast } = action;
  // The same message again replaces the earlier copy, so repeated clicks do not stack a pile of identical toasts.
  const rest = state.filter((t) => !(t.kind === toast.kind && t.message === toast.message));
  return [...rest, toast].slice(-MAX_TOASTS);
}

export type ConfirmTone = "primary" | "danger";

export interface ConfirmOptions {
  title: string;
  message?: string;
  /** Label of the action button. Defaults to "Confirm". */
  confirmLabel?: string;
  /** Label of the cancel button. Defaults to "Cancel". */
  cancelLabel?: string;
  /** "danger" paints the action button red: removing, cancelling, ending something. */
  tone?: ConfirmTone;
}

export const confirmDefaults = { confirmLabel: "Confirm", cancelLabel: "Cancel", tone: "primary" as ConfirmTone };
