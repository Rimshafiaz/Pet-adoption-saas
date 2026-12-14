import assert from "node:assert/strict";
import { test } from "node:test";

import { ApiError } from "@/lib/api/request";
import { DEFAULT_FILTERS } from "@/lib/pets/filters";
import { getPet, getPets } from "@/lib/pets/api";

import { failFetch, jsonResponse, mockFetch } from "../support/fetch";

const ID = "3f0b8c1e-5a7d-4c2b-9e1f-0a1b2c3d4e5f";

test("getPets sends only the mapped filters, uncached and without a token", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, { items: [], total: 0, limit: 24, offset: 24 }));
  await getPets({ ...DEFAULT_FILTERS, species: "cat", age: "baby", page: 2 });
  const url = new URL(calls[0].url);
  assert.equal(url.pathname, "/pets");
  assert.deepEqual(Object.fromEntries(url.searchParams), {
    species: "cat",
    min_age_months: "0",
    max_age_months: "11",
    status: "available",
    limit: "24",
    offset: "24",
  });
  assert.equal(calls[0].init.cache, "no-store");
  assert.equal(calls[0].headers.Authorization, undefined);
});

test("getPet returns null for a malformed id without calling the API", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, {}));
  assert.equal(await getPet("not-a-uuid"), null);
  assert.equal(await getPet(`${ID}/../me`), null);
  assert.equal(calls.length, 0);
});

test("getPet maps 404 and 422 to null", async (t) => {
  for (const status of [404, 422]) {
    mockFetch(t, () => jsonResponse(status, { detail: "Pet not found" }));
    assert.equal(await getPet(ID.replace("5f", status === 404 ? "60" : "61")), null);
  }
});

test("getPet rethrows other failures so the error page can offer a retry", async (t) => {
  mockFetch(t, () => jsonResponse(500, { detail: "boom" }));
  await assert.rejects(getPet(ID.replace("5f", "62")), (error) => error instanceof ApiError && error.status === 500);
  failFetch(t, new TypeError("fetch failed"));
  await assert.rejects(getPet(ID.replace("5f", "63")), (error) => error instanceof ApiError && error.status === 0);
});

test("getPet returns the detail on success", async (t) => {
  mockFetch(t, () => jsonResponse(200, { id: ID, name: "Mishi" }));
  assert.deepEqual(await getPet(ID), { id: ID, name: "Mishi" });
});
