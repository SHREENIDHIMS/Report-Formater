"use client";

import { useCallback } from "react";
import { api } from "@/lib/api/client.ts";
import type { ApiError } from "@/lib/api/errors.ts";
import type { TemplateSummary } from "@/lib/api/types.ts";
import {
  applicabilitySummary,
  requiresConfirmation,
  templateStatusLabel,
  templateStatusTone,
} from "@/lib/templates.ts";
import { useResource } from "@/lib/useResource.ts";
import { Badge, ErrorPanel, Loading, Warning } from "./ui.tsx";

const GLYPHS: Record<string, string> = {
  ok: "✓",
  info: "●",
  warn: "!",
  danger: "×",
  neutral: "○",
};

export function TemplatePicker({
  templates,
  pending,
  error,
  reload,
  selected,
  onSelect,
  confirmed,
  onConfirmChange,
  disabled,
}: {
  templates: TemplateSummary[] | null;
  pending: boolean;
  error: ApiError | null;
  reload: () => void;
  selected: TemplateSummary | null;
  onSelect: (template: TemplateSummary) => void;
  confirmed: boolean;
  onConfirmChange: (confirmed: boolean) => void;
  disabled: boolean;
}) {
  // The list carries status and counts; sources live on the detail endpoint.
  const detailLoader = useCallback(
    (signal: AbortSignal) =>
      selected === null ? Promise.resolve(null) : api.getTemplate(selected.id, signal),
    [selected],
  );
  const detail = useResource(selected?.id ?? "none", detailLoader);

  return (
    <fieldset className="min-w-0 space-y-3" disabled={disabled}>
      <legend className="it-section-title mb-3">2. Choose a template</legend>
      <p className="it-muted text-sm">
        The template is recorded with your report so its rules can be applied later. Formatting is not
        applied yet.
      </p>

      {pending && <Loading label="Loading templates…" />}
      {error && !pending && (
        <ErrorPanel title="The template list could not be loaded" error={error}>
          <button type="button" className="it-button it-button-secondary" onClick={reload}>
            Try again
          </button>
        </ErrorPanel>
      )}
      {!pending && !error && templates?.length === 0 && (
        <Warning title="No template is available yet">
          <p>
            No published template has been loaded on this server. You can still upload your report; no
            template will be recorded.
          </p>
        </Warning>
      )}

      {templates && templates.length > 0 && (
        <div className="grid gap-4" role="radiogroup" aria-label="Template">
          {templates.map((template) => {
            const version = template.latest_version;
            const tone = templateStatusTone(version.status);
            const blockers = version.publication_blockers.length;
            return (
              <label
                key={template.id}
                className="flex cursor-pointer flex-col items-start gap-2 rounded-card border border-border bg-surface p-4 text-sm has-[:checked]:border-accent has-[:checked]:bg-tint has-[:checked]:text-on-tint has-[:disabled]:cursor-not-allowed has-[:disabled]:bg-surface-2"
              >
                <span className="flex flex-wrap items-center gap-2">
                  <input
                    className="size-5 accent-primary"
                    type="radio"
                    name="template"
                    value={template.id}
                    checked={selected?.id === template.id}
                    onChange={() => onSelect(template)}
                  />
                  <span className="text-lg font-semibold">{template.display_name}</span>
                  <Badge tone={tone} glyph={GLYPHS[tone]}>
                    {templateStatusLabel(version.status)}
                  </Badge>
                </span>
                <span className="it-muted">
                  Version {version.version} · {version.rule_count} rules · {version.section_count}{" "}
                  sections
                </span>
                {blockers > 0 && (
                  <Badge tone="warn" glyph="!">
                    {blockers} publication {blockers === 1 ? "item" : "items"} open
                  </Badge>
                )}
              </label>
            );
          })}
        </div>
      )}

      {selected && (
        <div className="it-card-soft space-y-3 text-sm">
          <p>{applicabilitySummary(selected.applicability).join(" · ")}</p>
          {selected.applicability.note && <p className="it-muted">{selected.applicability.note}</p>}

          {selected.latest_version.publication_blockers.length > 0 && (
            <Warning title="Not ready for publication">
              <ul className="list-disc pl-5">
                {selected.latest_version.publication_blockers.map((blocker) => (
                  <li key={blocker}>{blocker}</li>
                ))}
              </ul>
            </Warning>
          )}

          {detail.pending && <Loading label="Loading the template's sources…" />}
          {detail.error && (
            <ErrorPanel title="The template details could not be loaded" error={detail.error}>
              <button type="button" className="it-button it-button-secondary" onClick={detail.reload}>
                Try again
              </button>
            </ErrorPanel>
          )}
          {detail.data && detail.data.sources.length > 0 && (
            <div className="space-y-2">
              <h3 className="font-semibold">Where this template comes from</h3>
              <ul className="list-disc space-y-1 pl-5">
                {detail.data.sources.map((source, index) => (
                  <li key={source.id ?? index}>
                    {source.url ? (
                      <a
                        className="text-accent underline"
                        href={source.url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {source.title ?? source.url}
                      </a>
                    ) : (
                      (source.title ?? "Untitled source")
                    )}
                    {source.checked_date && (
                      <span className="it-muted"> — checked {source.checked_date}</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {selected && requiresConfirmation(selected) && (
        <label className="flex cursor-pointer items-start gap-3 rounded-card border border-border bg-surface p-4 text-sm">
          <input
            className="mt-0.5 size-5 shrink-0 accent-primary"
            type="checkbox"
            checked={confirmed}
            onChange={(event) => onConfirmChange(event.target.checked)}
          />
          <span>
            I confirm this template applies to my course and scheme. I understand it is recorded as{" "}
            <strong>{templateStatusLabel(selected.latest_version.status)}</strong>, not as university
            approval, and that my college or department may add requirements.
          </span>
        </label>
      )}
    </fieldset>
  );
}
