import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

import ts from "typescript";

import { COMPILER_OPTIONS, compareTypes, type OpenApiSpec } from "../support/openapi-compare";

const root = process.cwd();
const entry = join(root, "lib/api/types/index.ts");
const spec = JSON.parse(readFileSync(join(root, "tests/fixtures/openapi.json"), "utf8")) as OpenApiSpec;

const EXCLUDED: Record<string, string> = {
  HTTPValidationError: "422 error envelope, parsed by ApiError in lib/api/request.ts",
  ValidationError: "422 error item, parsed by ApiError in lib/api/request.ts",
  Body_upload_photo_pets__pet_id__photos_post: "multipart upload body, sent as FormData (checked below)",
};

const RESPONSE_ONLY_FIELDS = [
  "id",
  "status",
  "created_at",
  "updated_at",
  "decided_at",
  "shelter_id",
  "adopter_id",
  "adopted_at",
  "applicant",
  "applicant_id",
  "pet_id",
];

const result = compareTypes(ts.createProgram([entry], COMPILER_OPTIONS), entry, spec, { excluded: EXCLUDED });

test("every frontend type matches its API schema", (t) => {
  t.diagnostic(`checked ${result.checked.length} types: ${result.checked.join(", ")}`);
  t.diagnostic(`excluded: ${Object.entries(EXCLUDED).map(([name, reason]) => `${name} (${reason})`).join("; ")}`);
  assert.deepEqual(result.mismatches, []);
});

test("no type comparison is skipped as unsupported", (t) => {
  for (const finding of result.unsupported) t.diagnostic(JSON.stringify(finding));
  assert.deepEqual(result.unsupported, []);
});

test("every schema used by the API is covered or explicitly excluded", () => {
  const covered = new Set([...result.checked, ...Object.keys(EXCLUDED)]);
  assert.deepEqual(
    Object.keys(spec.components.schemas).filter((name) => !covered.has(name)),
    [],
  );
});

test("request types carry no server-controlled fields", () => {
  const requestTypes = [...result.directions].filter(([, used]) => used.has("request")).map(([name]) => name);
  assert.ok(requestTypes.length >= 8, requestTypes.join(", "));
  for (const name of requestTypes) {
    const fields = Object.keys(spec.components.schemas[name].properties ?? {});
    assert.deepEqual(fields.filter((field) => RESPONSE_ONLY_FIELDS.includes(field)), [], name);
  }
});

test("no object schema is used as both request and response", () => {
  const both = [...result.directions].filter(
    ([name, used]) => !spec.components.schemas[name].enum && used.has("request") && used.has("response"),
  );
  assert.deepEqual(both.map(([name]) => name), []);
});

test("the photo upload is a multipart body with a single required 'file' field", () => {
  const upload = spec.paths["/pets/{pet_id}/photos"].post.requestBody?.content ?? {};
  assert.deepEqual(Object.keys(upload), ["multipart/form-data"]);
  const schema = spec.components.schemas.Body_upload_photo_pets__pet_id__photos_post;
  assert.deepEqual(Object.keys(schema.properties ?? {}), ["file"]);
  assert.deepEqual(schema.required, ["file"]);
});
