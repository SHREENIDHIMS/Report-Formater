"use client";

import type { ImportProfile, JobStatus } from "@/lib/api/types.ts";
import {
  detectedFeatureCount,
  groupFeatures,
  profileHeadline,
  SUPPORT_ORDER,
  supportCount,
  supportLabel,
  supportTone,
  totalRows,
} from "@/lib/import.ts";
import { formatBytes } from "@/lib/upload/file.ts";
import { Badge, Warning } from "./ui.tsx";

const GLYPHS: Record<string, string> = {
  supported: "✓",
  preserved_not_editable: "▣",
  warn_limited: "!",
  unsupported: "×",
};

/**
 * The stored DOC-003 inventory. Every value comes from the worker; nothing is
 * inferred here, and the panel never calls the result a score or an approval.
 */
export function ImportReview({
  profile,
  jobStatus,
}: {
  profile: ImportProfile;
  jobStatus: JobStatus | null;
}) {
  const groups = groupFeatures(profile.features);
  const totals = totalRows(profile.totals);
  const detected = detectedFeatureCount(profile.support_counts);
  const validation = profile.package_validation;
  const packageProblems = validation ? [...validation.errors, ...validation.warnings] : [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="it-section-title">What was found</h3>
        <Badge tone={profile.parsed_ok ? "ok" : "danger"} glyph={profile.parsed_ok ? "✓" : "!"}>
          {profile.parsed_ok ? "Readable" : "Not readable"}
        </Badge>
        {jobStatus === "failed" && (
          <Badge tone="danger" glyph="!">
            Job failed
          </Badge>
        )}
      </div>

      <p className="text-sm font-semibold">{profileHeadline(profile)}</p>
      <p className="it-muted text-sm">
        This is an inventory of what the file contains. It is not a validation result, a score or
        university approval.
      </p>

      {!profile.parsed_ok && (
        <Warning title="The file could not be read as a Word document" alert>
          <p>
            Nothing in your saved original was changed. Upload a report saved by Word as .docx, or
            check that the file opens in Word before trying again.
          </p>
        </Warning>
      )}

      <section aria-labelledby="import-totals-heading" className="space-y-3">
        <h4 id="import-totals-heading" className="font-semibold">
          Document totals
        </h4>
        <dl className="grid gap-3 sm:grid-cols-3">
          {totals.map((row) => (
            <div className="it-card-soft min-w-0" key={row.label}>
              <dt className="text-xs text-muted">{row.label}</dt>
              <dd className="text-lg font-semibold tabular-nums">{row.value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section aria-labelledby="import-support-heading" className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h4 id="import-support-heading" className="font-semibold">
            Support at a glance
          </h4>
          <p className="text-xs text-muted">
            {detected} detected {detected === 1 ? "kind" : "kinds"}
          </p>
        </div>
        <ul className="grid gap-2 sm:grid-cols-2">
          {SUPPORT_ORDER.map((level) => (
            <li
              className="it-card-soft flex flex-wrap items-center justify-between gap-2"
              key={level}
            >
              <Badge tone={supportTone(level)} glyph={GLYPHS[level] ?? "•"}>
                {supportLabel(level)}
              </Badge>
              <span className="tabular-nums text-sm">
                {supportCount(profile.support_counts, level)}
              </span>
            </li>
          ))}
        </ul>
      </section>

      {groups.length > 0 && (
        <section aria-labelledby="import-features-heading" className="space-y-3">
          <h4 id="import-features-heading" className="font-semibold">
            Detected features
          </h4>
          <div className="space-y-4">
            {groups.map((group) => (
              <div className="space-y-2" key={group.level}>
                <Badge tone={group.tone} glyph={GLYPHS[group.level] ?? "•"}>
                  {group.label}
                </Badge>
                <ul className="grid gap-2">
                  {group.features.map((feature) => (
                    <li
                      className="it-card-soft min-w-0 space-y-1 text-sm"
                      key={`${group.level}:${feature.feature}`}
                    >
                      <p className="flex flex-wrap items-baseline justify-between gap-2 font-semibold">
                        <span className="break-words">{feature.feature}</span>
                        <span className="tabular-nums text-muted">{feature.count}</span>
                      </p>
                      {feature.notes && <p className="break-words text-muted">{feature.notes}</p>}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      {profile.unsupported_elements.length > 0 && (
        <Warning title="Elements that cannot be carried forward">
          <p>
            These parts were found but are not supported by the formatter. They are still in your
            saved original.
          </p>
          <ul className="list-disc break-words pl-5 font-mono text-xs">
            {profile.unsupported_elements.map((element) => (
              <li key={element}>{element}</li>
            ))}
          </ul>
        </Warning>
      )}

      {profile.warnings.length > 0 && (
        <Warning title="Warnings about this file">
          <ul className="list-disc break-words pl-5">
            {profile.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </Warning>
      )}

      {validation && (
        <section aria-labelledby="import-package-heading" className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <h4 id="import-package-heading" className="font-semibold">
              Package checks
            </h4>
            <Badge tone={validation.valid ? "ok" : "danger"} glyph={validation.valid ? "✓" : "!"}>
              {validation.valid ? "Passed" : "Failed"}
            </Badge>
          </div>
          <p className="it-muted text-sm">
            {formatBytes(validation.file_size_bytes)} · {validation.entry_count} archive entries
          </p>
          {packageProblems.length > 0 && (
            <ul className="list-disc break-words pl-5 text-sm">
              {packageProblems.map((problem) => (
                <li key={problem}>{problem}</li>
              ))}
            </ul>
          )}
          {validation.macro_parts.length > 0 && (
            <p className="break-words text-sm text-danger">
              Macro parts: {validation.macro_parts.join(", ")}
            </p>
          )}
          {validation.path_traversal_entries.length > 0 && (
            <p className="break-words text-sm text-danger">
              Unsafe archive paths: {validation.path_traversal_entries.join(", ")}
            </p>
          )}
          {validation.suspicious_relationships.length > 0 && (
            <p className="break-words text-sm text-danger">
              Suspicious links: {validation.suspicious_relationships.join(", ")}
            </p>
          )}
        </section>
      )}

      <details>
        <summary className="min-h-11 cursor-pointer py-3 text-sm font-semibold text-accent">
          Inventory fingerprint (SHA-256)
        </summary>
        <p className="break-all font-mono text-xs">{profile.checksum_sha256}</p>
        <p className="it-muted text-xs">Profile schema {profile.schema_version}</p>
      </details>
    </div>
  );
}
