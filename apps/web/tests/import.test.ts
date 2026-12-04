import assert from "node:assert/strict";
import { test } from "node:test";
import type { ImportProfile, ImportSupportCounts, JobStatus } from "../src/lib/api/types.ts";
import {
  describeImportError,
  detectedFeatureCount,
  groupFeatures,
  isActiveJob,
  profileHeadline,
  SUPPORT_ORDER,
  supportCount,
  supportLabel,
  supportTone,
  totalRows,
} from "../src/lib/import.ts";

const counts: ImportSupportCounts = {
  supported: 3,
  preserved_not_editable: 2,
  warn_limited: 1,
  unsupported: 4,
};

function profile(overrides: Partial<ImportProfile> = {}): ImportProfile {
  return {
    schema_version: "1.0",
    checksum_sha256: "a".repeat(64),
    parsed_ok: true,
    source_size_bytes: 1024,
    totals: { paragraphs: 7, runs: 21, headings: 3, tables: 1, images: 0, sections: 2 },
    support_counts: { ...counts },
    features: [
      { feature: "body paragraphs", count: 7, support: "supported", notes: null, locations: [] },
      { feature: "heading styles", count: 3, support: "supported", notes: null, locations: [] },
      { feature: "tables", count: 1, support: "preserved_not_editable", notes: "Preserved as-is", locations: [] },
      { feature: "text boxes", count: 1, support: "warn_limited", notes: "May move", locations: [] },
      { feature: "embedded objects", count: 1, support: "unsupported", notes: "Not carried forward", locations: [] },
    ],
    unsupported_elements: ["w:object"],
    warnings: [],
    package_validation: null,
    ...overrides,
  };
}

test("support labels are honest and unknown levels are shown verbatim", () => {
  assert.equal(supportLabel("supported"), "Supported");
  assert.equal(supportLabel("preserved_not_editable"), "Preserved, not editable");
  assert.equal(supportLabel("warn_limited"), "Limited support");
  assert.equal(supportLabel("unsupported"), "Not supported");
  assert.equal(supportLabel("something-new"), "something-new");
});

test("a limited or unsupported feature is never toned as supported", () => {
  assert.equal(supportTone("supported"), "ok");
  assert.equal(supportTone("preserved_not_editable"), "info");
  assert.equal(supportTone("warn_limited"), "warn");
  assert.equal(supportTone("unsupported"), "danger");
  assert.equal(supportTone("unknown"), "neutral");
});

test("features are grouped in support order and empty groups are dropped", () => {
  const groups = groupFeatures(profile().features);
  assert.deepEqual(
    groups.map((group) => group.level),
    ["supported", "preserved_not_editable", "warn_limited", "unsupported"],
  );
  assert.equal(groups[0].features.length, 2);
  assert.equal(groups[0].label, "Supported");

  const onlySupported = groupFeatures([profile().features[0]]);
  assert.deepEqual(onlySupported.map((group) => group.level), ["supported"]);
});

test("counts and totals match the stored profile", () => {
  assert.equal(supportCount(counts, "unsupported"), 4);
  assert.equal(detectedFeatureCount(counts), 10);
  assert.deepEqual(
    totalRows(profile().totals).map((row) => row.label),
    ["Paragraphs", "Headings", "Tables", "Images", "Sections", "Text runs"],
  );
  assert.equal(totalRows(profile().totals)[0].value, 7);
});

test("the headline reports limited kinds without claiming a score", () => {
  assert.match(profileHeadline(profile()), /5 detected kinds need attention/);
  assert.doesNotMatch(profileHeadline(profile()), /approved|score/i);

  const clean = profile({
    support_counts: { supported: 2, preserved_not_editable: 1, warn_limited: 0, unsupported: 0 },
  });
  assert.match(profileHeadline(clean), /Everything detected is supported or preserved/);

  const unreadable = profile({ parsed_ok: false });
  assert.match(profileHeadline(unreadable), /could not be read/);
});

test("only queued and running jobs are active", () => {
  const active: JobStatus[] = ["queued", "running"];
  const settled: JobStatus[] = ["succeeded", "failed", "cancelled"];
  for (const status of active) assert.equal(isActiveJob(status), true);
  for (const status of settled) assert.equal(isActiveJob(status), false);
});

test("import failure codes get a safe explanation", () => {
  assert.match(describeImportError("IMPORT_PARSE_FAILED")!, /saved original is unchanged/);
  assert.match(describeImportError("IMPORT_CHECKSUM_MISMATCH")!, /not inspected/);
  assert.match(describeImportError("IMPORT_WORKER_LOST")!, /stopped unexpectedly/);
  assert.equal(describeImportError(null), null);
  assert.match(describeImportError("SOMETHING_ELSE")!, /saved original is unchanged/);
});

test("the support order is stable for the UI", () => {
  assert.deepEqual(SUPPORT_ORDER, [
    "supported",
    "preserved_not_editable",
    "warn_limited",
    "unsupported",
  ]);
});
