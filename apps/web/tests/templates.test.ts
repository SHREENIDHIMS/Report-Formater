import assert from "node:assert/strict";
import { test } from "node:test";
import type { TemplateSummary } from "../src/lib/api/types.ts";
import {
  applicabilitySummary,
  requiresConfirmation,
  templateGate,
  templateStatusLabel,
  templateStatusTone,
} from "../src/lib/templates.ts";

function template(overrides: Partial<TemplateSummary> = {}): TemplateSummary {
  return {
    id: "t1",
    university_code: "VTU",
    template_key: "vtu-be-btech-final-year-project-report",
    display_name: "VTU B.E./B.Tech. Final Year Project Report (Research Draft)",
    description: null,
    applicability: {
      courses: ["BE", "BTECH"],
      report_type: "final_year_project",
      requires_user_confirmation: true,
    },
    latest_version: {
      id: "v1",
      version: "0.1.0",
      status: "research-draft",
      is_verified: false,
      verified_at: null,
      verified_by: null,
      published_at: null,
      effective_from: null,
      effective_to: null,
      publication_blockers: ["Cohort mapping still open"],
      rule_count: 11,
      section_count: 14,
    },
    ...overrides,
  };
}

test("status labels are honest and unknown statuses are not hidden", () => {
  assert.equal(templateStatusLabel("research-draft"), "Research draft");
  assert.equal(templateStatusLabel("verified"), "Verified");
  assert.equal(templateStatusLabel("something-new"), "something-new");
});

test("a research draft is never toned as verified", () => {
  assert.equal(templateStatusTone("verified"), "ok");
  assert.equal(templateStatusTone("published"), "ok");
  assert.equal(templateStatusTone("deprecated"), "danger");
  assert.equal(templateStatusTone("research-draft"), "warn");
  assert.equal(templateStatusTone("draft"), "neutral");
});

test("confirmation is required only when the stored scope says so", () => {
  assert.equal(requiresConfirmation(template()), true);
  assert.equal(
    requiresConfirmation(
      template({ applicability: { ...template().applicability, requires_user_confirmation: false } }),
    ),
    false,
  );
});

test("the picker blocks until a template is chosen", () => {
  assert.equal(templateGate({ templates: null, selected: null, confirmed: false }), "Wait for the template list to load.");
  assert.match(templateGate({ templates: [template()], selected: null, confirmed: false })!, /Choose the template/);
});

test("a fresh install with no template stays usable", () => {
  assert.equal(templateGate({ templates: [], selected: null, confirmed: false }), null);
});

test("a template that needs confirmation blocks the upload until it is ticked", () => {
  const only = template();
  assert.match(templateGate({ templates: [only], selected: only, confirmed: false })!, /Confirm/);
  assert.equal(templateGate({ templates: [only], selected: only, confirmed: true }), null);
});

test("a template that does not need confirmation needs no checkbox", () => {
  const plain = template({
    applicability: { ...template().applicability, requires_user_confirmation: false },
  });
  assert.equal(templateGate({ templates: [plain], selected: plain, confirmed: false }), null);
});

test("applicability is summarised without inventing a scheme", () => {
  const summary = applicabilitySummary(template().applicability).join(" · ");
  assert.match(summary, /Courses: BE, BTECH/);
  assert.match(summary, /Report type: Final year project/);
  assert.match(summary, /Scheme: not confirmed/);

  const withScheme = applicabilitySummary({ ...template().applicability, scheme: "2022" }).join(" · ");
  assert.match(withScheme, /Scheme: 2022/);
});
