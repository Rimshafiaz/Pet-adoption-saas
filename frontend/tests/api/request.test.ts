import assert from "node:assert/strict";
import { test } from "node:test";

import { ApiError, apiRequest } from "@/lib/api/request";

import { failFetch, jsonResponse, mockFetch } from "../support/fetch";

const API = "http://api.invalid";

function isApiError(check: (error: ApiError) => boolean) {
  return (error: unknown) => error instanceof ApiError && check(error);
}

test("GET by default, base URL prefixed, no body and no Content-Type", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, { ok: true }));
  assert.deepEqual(await apiRequest("/pets"), { ok: true });
  assert.equal(calls[0].url, `${API}/pets`);
  assert.equal(calls[0].init.method, "GET");
  assert.equal(calls[0].init.body, undefined);
  assert.deepEqual(calls[0].headers, {});
});

test("query option is appended; absent values are dropped; empty query adds nothing", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, []));
  await apiRequest("/pets", { query: { species: "cat", size: undefined, offset: 0 } });
  assert.equal(calls[0].url, `${API}/pets?species=cat&offset=0`);
  await apiRequest("/pets", { query: { size: undefined } });
  assert.equal(calls[1].url, `${API}/pets`);
});

test("Bearer token header only when a token is given", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, {}));
  await apiRequest("/me", { token: "abc.def.ghi" });
  await apiRequest("/me", { token: "" });
  assert.equal(calls[0].headers.Authorization, "Bearer abc.def.ghi");
  assert.equal("Authorization" in calls[1].headers, false);
});

test("PUT is sent as PUT", async (t) => {
  const calls = mockFetch(t, () => new Response(null, { status: 204 }));
  assert.equal(await apiRequest("/pets/1/favourite", { method: "PUT" }), undefined);
  assert.equal(calls[0].init.method, "PUT");
});

test("JSON body is stringified with Content-Type, including falsy bodies", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(201, { id: "1" }));
  await apiRequest("/pets", { method: "POST", body: { name: "Biscuit", age_months: 0 } });
  assert.equal(calls[0].headers["Content-Type"], "application/json");
  assert.equal(calls[0].init.body, '{"name":"Biscuit","age_months":0}');
  await apiRequest("/x", { method: "POST", body: null });
  assert.equal(calls[1].init.body, "null");
  await apiRequest("/x", { method: "POST", body: false });
  assert.equal(calls[2].init.body, "false");
});

test("FormData body is passed through untouched with no Content-Type", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(201, { id: "p1" }));
  const form = new FormData();
  form.append("file", new Blob([new Uint8Array([0xff, 0xd8, 0xff])], { type: "image/jpeg" }), "pet.jpg");
  await apiRequest("/pets/1/photos", { method: "POST", body: form, token: "t" });
  assert.equal(calls[0].init.body, form);
  assert.equal("Content-Type" in calls[0].headers, false);
  assert.equal(calls[0].headers.Authorization, "Bearer t");
});

test("cache option is passed through", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, {}));
  await apiRequest("/pets", { cache: "no-store" });
  assert.equal(calls[0].init.cache, "no-store");
});

test("204 and empty successful bodies return undefined", async (t) => {
  mockFetch(t, (call) =>
    call.url.endsWith("/empty") ? new Response("", { status: 200 }) : new Response(null, { status: 204 }),
  );
  assert.equal(await apiRequest("/x", { method: "DELETE" }), undefined);
  assert.equal(await apiRequest("/empty"), undefined);
});

test("JSON scalars and null are returned as parsed", async (t) => {
  mockFetch(t, (call) => new Response(call.url.endsWith("/null") ? "null" : "[]", { status: 200 }));
  assert.equal(await apiRequest("/null"), null);
  assert.deepEqual(await apiRequest("/list"), []);
});

test("successful non-JSON body is an ApiError, not returned as data", async (t) => {
  mockFetch(t, () => new Response("<html>ok</html>", { status: 200 }));
  await assert.rejects(
    apiRequest("/x"),
    isApiError((e) => e.status === 200 && e.detail === null && e.message === "Unexpected response from the server"),
  );
});

test("FastAPI string detail becomes the message", async (t) => {
  mockFetch(t, () => jsonResponse(409, { detail: "Pet is not available" }, "Conflict"));
  await assert.rejects(
    apiRequest("/x"),
    isApiError(
      (e) =>
        e.status === 409 &&
        e.detail === "Pet is not available" &&
        e.message === "Pet is not available" &&
        e.name === "ApiError",
    ),
  );
});

test("FastAPI 422 validation list is kept and joined into the message", async (t) => {
  const issues = [
    { loc: ["body", "name"], msg: "Field required", type: "missing" },
    { loc: ["body", "age_months"], msg: "Input should be greater than or equal to 0", type: "greater_than_equal" },
  ];
  mockFetch(t, () => jsonResponse(422, { detail: issues }, "Unprocessable Entity"));
  await assert.rejects(
    apiRequest("/x"),
    isApiError(
      (e) =>
        e.status === 422 &&
        Array.isArray(e.detail) &&
        e.detail.length === 2 &&
        e.detail[0].loc[1] === "name" &&
        e.message === "Field required; Input should be greater than or equal to 0",
    ),
  );
});

test("non-JSON error body (proxy HTML) gives a status-based message", async (t) => {
  mockFetch(t, () => new Response("<html><h1>502 Bad Gateway</h1></html>", { status: 502, statusText: "Bad Gateway" }));
  await assert.rejects(
    apiRequest("/x"),
    isApiError((e) => e.status === 502 && e.detail === null && e.message === "Request failed (502 Bad Gateway)"),
  );
});

test("error without statusText or body still has a readable message", async (t) => {
  mockFetch(t, () => new Response("", { status: 500 }));
  await assert.rejects(
    apiRequest("/x"),
    isApiError((e) => e.status === 500 && e.message === "Request failed (500)"),
  );
});

test("unexpected detail shapes are not trusted", async (t) => {
  const payloads: unknown[] = [
    { detail: { code: 1 } },
    { detail: [] },
    { detail: [{ msg: 1, loc: [] }] },
    { detail: ["x"] },
    { message: "x" },
    "plain string",
    [1, 2],
  ];
  let current: unknown;
  mockFetch(t, () => jsonResponse(400, current, "Bad Request"));
  for (const payload of payloads) {
    current = payload;
    await assert.rejects(
      apiRequest("/x"),
      isApiError((e) => e.detail === null && e.message === "Request failed (400 Bad Request)"),
      JSON.stringify(payload),
    );
  }
});

test("network failure (fetch TypeError) becomes ApiError status 0", async (t) => {
  failFetch(t, new TypeError("fetch failed"));
  await assert.rejects(
    apiRequest("/x"),
    isApiError((e) => e.status === 0 && e.detail === null && e.message === "Could not reach the server"),
  );
});

test("other errors from fetch are rethrown unchanged", async (t) => {
  const abort = new DOMException("The operation was aborted.", "AbortError");
  failFetch(t, abort);
  await assert.rejects(apiRequest("/x"), (e: unknown) => e === abort);
});

test("ApiError keeps the default message when no fallback is given", () => {
  const e = new ApiError(418, null);
  assert.equal(e.message, "Request failed with status 418");
  assert.ok(e instanceof Error);
});
