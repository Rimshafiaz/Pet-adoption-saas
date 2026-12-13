import assert from "node:assert/strict";
import { test } from "node:test";

import { isUnauthenticated } from "@/lib/api/auth-errors";
import { createAuthedRequest } from "@/lib/api/client";
import { ApiError } from "@/lib/api/request";

import { jsonResponse, mockFetch } from "../support/fetch";

test("a session token is sent as a Bearer header", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, { id: "u1" }));
  const request = createAuthedRequest(async () => "session.access.token");
  assert.deepEqual(await request("/me"), { id: "u1" });
  assert.equal(calls[0].headers.Authorization, "Bearer session.access.token");
});

test("no session (signed out, or refresh failed) sends no Authorization header and surfaces the 401", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(401, { detail: "Not authenticated" }, "Unauthorized"));
  const request = createAuthedRequest(async () => undefined);
  await assert.rejects(request("/me"), (e: unknown) => isUnauthenticated(e));
  assert.equal("Authorization" in calls[0].headers, false);
});

test("an expired or invalid token is sent as is and the backend's 401 is surfaced", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(401, { detail: "Invalid or expired token" }, "Unauthorized"));
  const request = createAuthedRequest(async () => "expired.token");
  await assert.rejects(
    request("/me"),
    (e: unknown) => isUnauthenticated(e) && e.message === "Invalid or expired token",
  );
  assert.equal(calls[0].headers.Authorization, "Bearer expired.token");
});

test("the token is read for every request, so a refreshed session is used", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, {}));
  const tokens = ["first", "second"];
  const request = createAuthedRequest(async () => tokens.shift());
  await request("/me");
  await request("/me");
  assert.deepEqual(
    calls.map((call) => call.headers.Authorization),
    ["Bearer first", "Bearer second"],
  );
});

test("request options other than the token are passed through", async (t) => {
  const calls = mockFetch(t, () => new Response(null, { status: 204 }));
  const request = createAuthedRequest(async () => "t");
  await request("/pets/1/favourite", { method: "PUT", query: { a: 1 } });
  assert.equal(calls[0].init.method, "PUT");
  assert.equal(calls[0].url, "http://api.invalid/pets/1/favourite?a=1");
});

test("a failure to read the session is not turned into an API error", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, {}));
  const failure = new Error("storage unavailable");
  const request = createAuthedRequest(async () => {
    throw failure;
  });
  await assert.rejects(request("/me"), (e: unknown) => e === failure && !(e instanceof ApiError));
  assert.equal(calls.length, 0);
});
