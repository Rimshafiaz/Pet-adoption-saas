import assert from "node:assert/strict";
import { test } from "node:test";

import { compareTypes, programFromFiles, type OpenApiSpec, type SchemaObject } from "./openapi-compare";

const ENTRY = "/virtual/types.ts";

function specWith(schemas: Record<string, SchemaObject>, request: string[], response: string[]): OpenApiSpec {
  const paths: OpenApiSpec["paths"] = {};
  for (const name of request) {
    paths[`/req/${name}`] = {
      post: { requestBody: { content: { "application/json": { schema: { $ref: `#/components/schemas/${name}` } } } } },
    };
  }
  for (const name of response) {
    paths[`/res/${name}`] = {
      get: { responses: { "200": { content: { "application/json": { schema: { $ref: `#/components/schemas/${name}` } } } } } },
    };
  }
  return { paths, components: { schemas } };
}

const SCHEMAS: Record<string, SchemaObject> = {
  Kind: { type: "string", enum: ["a", "b"] },
  Child: { type: "object", properties: { id: { type: "string" } }, required: ["id"] },
  ItemRead: {
    type: "object",
    properties: {
      id: { type: "string", format: "uuid" },
      count: { type: "integer" },
      note: { anyOf: [{ type: "string" }, { type: "null" }] },
      kind: { $ref: "#/components/schemas/Kind" },
      flag: { type: "boolean" },
      children: { type: "array", items: { $ref: "#/components/schemas/Child" } },
      parent: { anyOf: [{ $ref: "#/components/schemas/Child" }, { type: "null" }] },
      total: { type: "integer", default: 0 } as SchemaObject,
    },
    required: ["id", "count", "note", "kind", "flag", "children", "parent"],
  },
  ItemCreate: {
    type: "object",
    properties: {
      name: { type: "string" },
      note: { anyOf: [{ type: "string" }, { type: "null" }] },
    },
    required: ["name"],
  },
};

const SPEC = specWith(SCHEMAS, ["ItemCreate"], ["ItemRead"]);

const GOOD = `
export type Kind = "a" | "b";
export type Child = { id: string };
export type ItemRead = {
  id: string;
  count: number;
  note: string | null;
  kind: Kind;
  flag: boolean;
  children: Child[];
  parent: Child | null;
  total: number;
};
export type ItemCreate = { name: string; note?: string | null };
`;

function compare(source: string, spec: OpenApiSpec = SPEC) {
  return compareTypes(programFromFiles({ [ENTRY]: source }), ENTRY, spec, { excluded: {} });
}

function problems(source: string) {
  return compare(source).mismatches.map((m) => [m.type, m.field ?? "", m.problem].join(" / "));
}

test("a matching set of types has no mismatches", () => {
  const result = compare(GOOD);
  assert.deepEqual(result.mismatches, []);
  assert.deepEqual(result.unsupported, []);
  assert.deepEqual(result.checked, ["Child", "ItemCreate", "ItemRead", "Kind"]);
});

test("detects a missing field", () => {
  assert.deepEqual(problems(GOOD.replace("  count: number;\n", "")), ["ItemRead / count / missing in frontend type"]);
});

test("detects an extra field", () => {
  assert.deepEqual(problems(GOOD.replace("  total: number;\n", "  total: number;\n  extra: string;\n")), [
    "ItemRead / extra / not in the API schema",
  ]);
});

test("detects missing nullability", () => {
  assert.deepEqual(problems(GOOD.replace("note: string | null;", "note: string;")), [
    "ItemRead / note / type string != null|string",
  ]);
});

test("detects extra nullability", () => {
  assert.deepEqual(problems(GOOD.replace("count: number;", "count: number | null;")), [
    "ItemRead / count / type null|number != number",
  ]);
});

test("detects a wrong primitive type", () => {
  assert.deepEqual(problems(GOOD.replace("count: number;", "count: string;")), [
    "ItemRead / count / type string != number",
  ]);
});

test("detects wrong or missing enum values, in the enum and where it is used", () => {
  assert.deepEqual(problems(GOOD.replace('"a" | "b"', '"a" | "c"')), [
    'Kind /  / enum values lit:"a"|lit:"c" != lit:"a"|lit:"b"',
    'ItemRead / kind / type lit:"a"|lit:"c" != lit:"a"|lit:"b"',
  ].sort((a, b) => (a.startsWith("Kind") ? 1 : -1) - (b.startsWith("Kind") ? 1 : -1)));
});

test("detects a wrong nested reference and a wrong array element", () => {
  const source = GOOD.replace("children: Child[];", "children: Kind[];").replace("parent: Child | null;", "parent: ItemCreate | null;");
  assert.deepEqual(problems(source), [
    'ItemRead / children / type array<lit:"a"|lit:"b"> != array<ref:Child>',
    "ItemRead / parent / type null|ref:ItemCreate != null|ref:Child",
  ]);
});

test("detects an array where a single value is expected", () => {
  assert.deepEqual(problems(GOOD.replace("parent: Child | null;", "parent: Child[] | null;")), [
    "ItemRead / parent / type array<ref:Child>|null != null|ref:Child",
  ]);
});

test("request optionality must match the API's required list", () => {
  assert.deepEqual(problems(GOOD.replace("{ name: string; note?: string | null }", "{ name?: string; note: string | null }")), [
    "ItemCreate / name / required by the API but optional in the frontend",
    "ItemCreate / note / optional in the API but required in the frontend",
  ]);
});

test("response fields must never be optional, even when the API marks them as defaulted", () => {
  assert.deepEqual(problems(GOOD.replace("total: number;", "total?: number;")), [
    "ItemRead / total / response fields are always present and must not be optional",
  ]);
});

test("detects a missing type, a stray type and an anonymous nested object", () => {
  const source = GOOD.replace("export type Child = { id: string };", "export type Stray = { id: string };").replace(
    "children: Child[];",
    "children: { id: string }[];",
  ).replace("parent: Child | null;", "parent: Stray | null;");
  const result = compare(source);
  assert.ok(result.mismatches.some((m) => m.type === "Child" && m.problem === "no exported frontend type for this schema"));
  assert.ok(result.mismatches.some((m) => m.type === "Stray" && m.problem === "exported frontend type has no schema"));
  assert.ok(result.unsupported.some((m) => m.field === "children" && m.problem.startsWith("frontend: anonymous object type")));
});

test("any and unknown are reported as unsupported, not accepted", () => {
  const result = compare(GOOD.replace("count: number;", "count: any;"));
  assert.ok(result.unsupported.some((m) => m.field === "count"));
  assert.ok(result.mismatches.some((m) => m.field === "count"));
});

test("schemas are classified by how operations use them", () => {
  const result = compare(GOOD);
  assert.deepEqual([...(result.directions.get("ItemCreate") ?? [])], ["request"]);
  assert.deepEqual([...(result.directions.get("ItemRead") ?? [])], ["response"]);
  assert.deepEqual([...(result.directions.get("Child") ?? [])], ["response"]);
  assert.deepEqual([...(result.directions.get("Kind") ?? [])], ["response"]);
});

test("an object schema used by no operation is reported", () => {
  const spec = specWith({ ...SCHEMAS, Orphan: { type: "object", properties: {}, required: [] } }, ["ItemCreate"], ["ItemRead"]);
  const result = compare(`${GOOD}\nexport type Orphan = Record<string, never>;`, spec);
  assert.ok(result.mismatches.some((m) => m.type === "Orphan" && m.problem === "schema is not used by any operation"));
});
