import assert from "node:assert/strict";
import { test } from "node:test";
import { ApiError, parseErrorBody } from "../src/lib/api/errors.ts";
import type { CompletedUpload, InitiatedUpload, Upload, UploadInitiate } from "../src/lib/api/types.ts";
import { apiUrl } from "../src/lib/api/url.ts";
import { checkTitle } from "../src/lib/format.ts";
import { checkFile, MAX_UPLOAD_BYTES, sha256Hex } from "../src/lib/upload/file.ts";
import { attemptFor, explainError, recoveryFor, runUpload, type UploadApi, type UploadAttempt } from "../src/lib/upload/flow.ts";

const body: UploadInitiate = {
  project_id: "p",
  file_name: "report.docx",
  size_bytes: 3,
  sha256: "abc",
  mode: "automatic",
};

const completed: CompletedUpload = {
  upload_id: "u",
  status: "completed",
  document_id: "d",
  version_id: "v",
  job_id: "j",
  warnings: [],
};

const initiated: InitiatedUpload = {
  upload_id: "u",
  status: "awaiting_content",
  method: "PUT",
  upload_url: "/uploads/u/content",
  max_bytes: 100,
  expires_at: "2030-01-01T00:00:00Z",
};

const stored = (status: Upload["status"], extra: Partial<Upload> = {}): Upload => ({
  upload_id: "u",
  project_id: "p",
  file_name: "report.docx",
  size_bytes: 3,
  status,
  expires_at: initiated.expires_at,
  document_id: null,
  version_id: null,
  job_id: null,
  error_code: null,
  warnings: [],
  template_version_id: null,
  ...extra,
});

const fail = (code: string, status = 409) => new ApiError(status, code, code);

/** A deterministic API: each queued failure is thrown once, then calls succeed. */
function fakeApi(script: { initiate?: Error[]; put?: Error[]; complete?: Error[]; get?: Upload } = {}) {
  const calls: string[] = [];
  const throwNext = (queue: Error[] | undefined) => {
    const error = queue?.shift();
    if (error) throw error;
  };
  const api: UploadApi = {
    async initiateUpload(_body, key) {
      calls.push(`initiate:${key}`);
      throwNext(script.initiate);
      return initiated;
    },
    async putContent(url) {
      calls.push(`put:${url}`);
      throwNext(script.put);
    },
    async completeUpload(_id, key) {
      calls.push(`complete:${key}`);
      throwNext(script.complete);
      return completed;
    },
    async getUpload() {
      calls.push("get");
      assert.ok(script.get, "unexpected GET");
      return script.get;
    },
  };
  return { api, calls };
}

const keys = () => {
  let count = 0;
  return () => `k${++count}`;
};

const run = (api: UploadApi, attempt: UploadAttempt) =>
  runUpload({ api, attempt, body, file: new Blob(["abc"]), onStep: () => {}, onProgress: () => {} });

test("success runs initiate, PUT, complete in order", async () => {
  const { api, calls } = fakeApi();
  assert.deepEqual(await run(api, attemptFor(null, body, keys())), completed);
  assert.deepEqual(calls, ["initiate:k1", "put:/uploads/u/content", "complete:k2"]);
});

test("a lost initiate response is retried with the same key", async () => {
  const { api, calls } = fakeApi({ initiate: [fail("NETWORK_ERROR", 0)] });
  const attempt = attemptFor(null, body, keys());
  await assert.rejects(run(api, attempt), { code: "NETWORK_ERROR" });
  await run(api, attemptFor(attempt, body));
  assert.deepEqual(calls.slice(0, 2), ["initiate:k1", "initiate:k1"]);
});

test("retrying completion does not register or send the file again", async () => {
  const { api, calls } = fakeApi({ complete: [fail("SCAN_UNAVAILABLE", 503)] });
  const attempt = attemptFor(null, body, keys());
  await assert.rejects(run(api, attempt), { code: "SCAN_UNAVAILABLE" });
  calls.length = 0;
  await run(api, attempt);
  assert.deepEqual(calls, ["complete:k2"]);
});

for (const code of ["UPLOAD_CHECKSUM_MISMATCH", "UPLOAD_SIZE_MISMATCH", "UPLOAD_CONTENT_MISSING"]) {
  test(`${code} on completion sends the file again on retry`, async () => {
    const { api, calls } = fakeApi({ complete: [fail(code)] });
    const attempt = attemptFor(null, body, keys());
    await assert.rejects(run(api, attempt), { code });
    calls.length = 0;
    await run(api, attempt);
    assert.deepEqual(calls, ["put:/uploads/u/content", "complete:k2"]);
  });
}

test("an upload that already completed is recovered, not duplicated", async () => {
  const { api, calls } = fakeApi({
    complete: [fail("UPLOAD_NOT_ACCEPTING")],
    get: stored("completed", { document_id: "d", version_id: "v", job_id: "j" }),
  });
  assert.deepEqual(await run(api, attemptFor(null, body, keys())), completed);
  assert.equal(calls.at(-1), "get");
});

test("a PUT refused because the bytes arrived earlier goes on to completion", async () => {
  const { api, calls } = fakeApi({ put: [fail("UPLOAD_NOT_ACCEPTING")], get: stored("received") });
  await run(api, attemptFor(null, body, keys()));
  assert.deepEqual(calls.slice(-2), ["get", "complete:k2"]);
});

test("a rejected upload reports its stored reason", async () => {
  const { api } = fakeApi({
    complete: [fail("UPLOAD_NOT_ACCEPTING")],
    get: stored("rejected", { error_code: "MALWARE_DETECTED" }),
  });
  await assert.rejects(run(api, attemptFor(null, body, keys())), { code: "MALWARE_DETECTED" });
});

test("keys are kept for an identical request and replaced for a changed one", () => {
  const first = attemptFor(null, body, keys());
  assert.equal(attemptFor(first, { ...body }), first);
  for (const change of [
    { mode: "hybrid" as const },
    { title: "Other" },
    { sha256: "def" },
    { template_version_id: "t1" },
  ]) {
    assert.notEqual(attemptFor(first, { ...body, ...change }, () => "new"), first);
  }
});

test("a changed template after a failure gets fresh idempotency keys", () => {
  const first = attemptFor(null, { ...body, template_version_id: "t1" }, keys());
  assert.equal(attemptFor(first, { ...body, template_version_id: "t1" }), first);
  const changed = attemptFor(first, { ...body, template_version_id: "t2" }, () => "new");
  assert.notEqual(changed, first);
  assert.equal(changed.initiateKey, "new");
});

test("each error code leads to the right way out", () => {
  for (const code of ["DOCX_REJECTED", "MALWARE_DETECTED", "UPLOAD_TOO_LARGE"]) {
    assert.equal(recoveryFor(code), "replace");
  }
  for (const code of ["UPLOAD_EXPIRED", "IDEMPOTENCY_CONFLICT", "TEMPLATE_UNAVAILABLE", "TEMPLATE_NOT_APPLICABLE"]) {
    assert.equal(recoveryFor(code), "restart");
  }
  for (const code of ["NETWORK_ERROR", "SCAN_UNAVAILABLE", "PROJECT_ARCHIVED", "UPLOAD_CHECKSUM_MISMATCH"]) {
    assert.equal(recoveryFor(code), "retry");
  }
});

test("template refusals tell the student to choose another template", () => {
  const unavailable = explainError(fail("TEMPLATE_UNAVAILABLE", 422));
  const notApplicable = explainError(fail("TEMPLATE_NOT_APPLICABLE", 422));
  assert.match(unavailable.join(" "), /Choose another template/);
  assert.match(notApplicable.join(" "), /does not apply/);
});

test("file checks cover extension, emptiness, size and name length", () => {
  assert.equal(checkFile({ name: "Report.DOCX", size: MAX_UPLOAD_BYTES }), null);
  assert.match(checkFile({ name: "report.doc", size: 1 })!, /\.docx/);
  assert.match(checkFile({ name: ".docx", size: 1 })!, /needs a name/);
  assert.match(checkFile({ name: "report.docx", size: 0 })!, /empty/);
  assert.match(checkFile({ name: "report.docx", size: MAX_UPLOAD_BYTES + 1 })!, /limit/);
  assert.match(checkFile({ name: `${"a".repeat(251)}.docx`, size: 1 })!, /255/);
});

test("SHA-256 is lowercase hex", async () => {
  assert.equal(
    await sha256Hex(new TextEncoder().encode("abc")),
    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
  );
});

test("titles follow the API rule", () => {
  assert.equal(checkTitle("My report"), null);
  assert.ok(checkTitle("   "));
  assert.ok(checkTitle("a\tb"));
  assert.ok(checkTitle("a".repeat(301)));
});

test("upload URLs stay on the API", () => {
  assert.equal(apiUrl("http://x/api/v1/", "/uploads/u"), "http://x/api/v1/uploads/u");
  assert.throws(() => apiUrl("http://x/api/v1", "https://elsewhere.test/put"));
  assert.throws(() => apiUrl("http://x/api/v1", "//elsewhere.test/put"));
});

test("error bodies are read, and unreadable ones get a safe message", () => {
  const parsed = parseErrorBody(
    422,
    JSON.stringify({ error: { code: "DOCX_REJECTED", message: "No.", request_id: "req_1", details: [{ code: "NOT_A_DOCX" }] } }),
    null,
  );
  assert.deepEqual([parsed.code, parsed.requestId, parsed.details], ["DOCX_REJECTED", "req_1", [{ code: "NOT_A_DOCX" }]]);
  assert.equal(parseErrorBody(502, "<html>", "req_2").code, "UNEXPECTED_RESPONSE");
});
