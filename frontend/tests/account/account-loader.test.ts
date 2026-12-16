import assert from "node:assert/strict";
import { test } from "node:test";

import { createAccountLoader } from "@/lib/account/account-loader";
import { guardDecision, guardDuringLogOut, type AccountState } from "@/lib/account/guard";
import { ApiError } from "@/lib/api/request";
import type { UserRead } from "@/lib/api/types";
import type { AuthSnapshot } from "@/lib/auth/auth-session";

const person = (id: string): UserRead => ({
  id,
  email: `${id}@example.com`,
  display_name: id,
  role: "adopter",
  created_at: "2026-12-13T00:00:00Z",
  shelter: null,
});

const signedIn = (userId: string): AuthSnapshot => ({ status: "signed-in", userId });
const SIGNED_OUT: AuthSnapshot = { status: "signed-out", userId: null };
const UNKNOWN: AuthSnapshot = { status: "unknown", userId: null };

function setup() {
  const requests: { resolve: (user: UserRead) => void; reject: (error: unknown) => void }[] = [];
  const states: AccountState[] = [];
  const loader = createAccountLoader({
    fetchMe: () => new Promise<UserRead>((resolve, reject) => requests.push({ resolve, reject })),
    onChange: (state) => states.push(state),
  });
  return { loader, requests, states };
}

const flush = () => new Promise((resolve) => setImmediate(resolve));

test("while the session is unknown the account stays loading and /me isn't called", () => {
  const t = setup();
  t.loader.session(UNKNOWN);
  assert.equal(t.requests.length, 0);
  assert.deepEqual(t.loader.getState(), { status: "loading" });
});

test("a signed-in session loads /me once and becomes ready", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.loader.session(signedIn("u1"));
  assert.equal(t.requests.length, 1);
  t.requests[0].resolve(person("u1"));
  await flush();
  assert.deepEqual(t.loader.getState(), { status: "ready", user: person("u1") });
});

test("a signed-out session clears the account without calling /me", () => {
  const t = setup();
  t.loader.session(SIGNED_OUT);
  assert.equal(t.requests.length, 0);
  assert.deepEqual(t.loader.getState(), { status: "signed-out" });
});

test("signing out clears loaded account data immediately", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.requests[0].resolve(person("u1"));
  await flush();
  t.loader.session(SIGNED_OUT);
  assert.deepEqual(t.loader.getState(), { status: "signed-out" });
});

test("a /me response that arrives after sign-out is ignored", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.loader.session(SIGNED_OUT);
  t.requests[0].resolve(person("u1"));
  await flush();
  assert.deepEqual(t.loader.getState(), { status: "signed-out" });
});

test("a slow /me for the previous user never overwrites the newer user's account", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.loader.session(SIGNED_OUT);
  t.loader.session(signedIn("u2"));
  t.requests[1].resolve(person("u2"));
  await flush();
  t.requests[0].resolve(person("u1"));
  await flush();
  assert.deepEqual(t.loader.getState(), { status: "ready", user: person("u2") });
});

test("a late failure from an old request doesn't replace the current account", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.loader.session(signedIn("u2"));
  t.requests[1].resolve(person("u2"));
  await flush();
  t.requests[0].reject(new ApiError(401, "Invalid or expired token"));
  await flush();
  assert.deepEqual(t.loader.getState(), { status: "ready", user: person("u2") });
});

test("a genuine sign-in after signing out loads /me again", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.requests[0].resolve(person("u1"));
  await flush();
  t.loader.session(SIGNED_OUT);
  t.loader.session(signedIn("u1"));
  assert.equal(t.requests.length, 2);
  t.requests[1].resolve(person("u1"));
  await flush();
  assert.deepEqual(t.loader.getState(), { status: "ready", user: person("u1") });
});

test("/me errors map to the usual account states", async () => {
  for (const [error, expected] of [
    [new ApiError(401, "Not authenticated"), { status: "signed-out" }],
    [new ApiError(403, "Onboarding required"), { status: "needs-onboarding" }],
    [new ApiError(0, "Could not reach the server"), { status: "error", message: "Could not reach the server" }],
  ] as const) {
    const t = setup();
    t.loader.session(signedIn("u1"));
    t.requests[0].reject(error);
    await flush();
    assert.deepEqual(t.loader.getState(), expected);
  }
});

test("retry reloads /me for the signed-in user, and ignores the superseded request", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.requests[0].reject(new ApiError(0, "Could not reach the server"));
  await flush();
  t.loader.retry();
  assert.deepEqual(t.loader.getState(), { status: "loading" });
  t.requests[1].resolve(person("u1"));
  await flush();
  assert.deepEqual(t.loader.getState(), { status: "ready", user: person("u1") });
});

test("a saved profile replaces the account without reloading, and beats an older /me", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.requests[0].resolve(person("u1"));
  await flush();
  t.loader.retry();
  const saved = { ...person("u1"), display_name: "Renamed" };
  t.loader.replace(saved);
  assert.deepEqual(t.loader.getState(), { status: "ready", user: saved });
  t.requests[1].resolve(person("u1"));
  await flush();
  assert.deepEqual(t.loader.getState(), { status: "ready", user: saved });
});

test("replace is ignored for another user or when the account isn't ready", async () => {
  const t = setup();
  t.loader.replace(person("u1"));
  assert.deepEqual(t.loader.getState(), { status: "loading" });
  t.loader.session(signedIn("u1"));
  t.requests[0].resolve(person("u1"));
  await flush();
  t.loader.replace(person("u2"));
  assert.deepEqual(t.loader.getState(), { status: "ready", user: person("u1") });
  t.loader.session(SIGNED_OUT);
  t.loader.replace(person("u1"));
  assert.deepEqual(t.loader.getState(), { status: "signed-out" });
});

test("retry does nothing when nobody is signed in", () => {
  const t = setup();
  t.loader.retry();
  t.loader.session(SIGNED_OUT);
  t.loader.retry();
  assert.equal(t.requests.length, 0);
});

test("after dispose (unmount, or Strict Mode's first pass) nothing is applied", async () => {
  const t = setup();
  t.loader.session(signedIn("u1"));
  t.loader.dispose();
  t.requests[0].resolve(person("u1"));
  t.loader.session(SIGNED_OUT);
  await flush();
  assert.deepEqual(t.states, []);
});

test("a log-out in progress owns navigation, so the guard waits instead of redirecting to login", () => {
  const signedOut: AccountState = { status: "signed-out" };
  const decision = guardDecision(signedOut, { pathname: "/me", kind: "account" });
  assert.equal(decision.action, "redirect");
  assert.deepEqual(guardDuringLogOut(decision, signedOut, "pending"), { action: "wait" });
  assert.deepEqual(guardDuringLogOut(decision, signedOut, "signed-out"), { action: "wait" });
  assert.equal(guardDuringLogOut(decision, signedOut, "idle"), decision);
  assert.equal(guardDuringLogOut(decision, signedOut, "failed"), decision);
});

test("other redirects are never held back by a log-out", () => {
  const ready: AccountState = { status: "ready", user: person("u1") };
  const decision = guardDecision(ready, { pathname: "/shelter", kind: "account" });
  assert.equal(decision.action, "redirect");
  assert.equal(guardDuringLogOut(decision, ready, "pending"), decision);
});
