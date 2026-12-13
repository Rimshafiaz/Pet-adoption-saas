import assert from "node:assert/strict";
import { test } from "node:test";

import { SignOutError, signOut, type SignOutClient } from "@/lib/auth/sign-out";

type Outcome = "ok" | "error" | "throw" | "ok-but-session-kept" | "cleared-then-error";

function fakeAuth(global: Outcome, local: Outcome, options: { getSessionThrows?: boolean } = {}) {
  const calls: string[] = [];
  let session: object | null = { user: "u1" };
  const run = (outcome: Outcome) => {
    if (outcome === "throw") throw new TypeError("Failed to fetch");
    if (outcome === "error") return { error: new Error("sign-out failed") };
    if (outcome === "cleared-then-error") {
      session = null;
      return { error: new TypeError("Failed to fetch") };
    }
    if (outcome === "ok") session = null;
    return { error: null };
  };
  const auth: SignOutClient = {
    async signOut(opts) {
      const scope = opts?.scope ?? "global";
      calls.push(scope);
      return run(scope === "local" ? local : global);
    },
    async getSession() {
      calls.push("getSession");
      if (options.getSessionThrows) throw new Error("storage unavailable");
      return { data: { session } };
    },
  };
  return { auth, calls, hasSession: () => session !== null };
}

test("a successful sign-out is confirmed by checking the session is gone", async () => {
  const { auth, calls, hasSession } = fakeAuth("ok", "ok");
  assert.equal(await signOut(auth), "global");
  assert.deepEqual(calls, ["global", "getSession"]);
  assert.equal(hasSession(), false);
});

test("when the global sign-out returns an error, this device is still signed out", async () => {
  const { auth, calls, hasSession } = fakeAuth("error", "ok");
  assert.equal(await signOut(auth), "local");
  assert.deepEqual(calls, ["global", "getSession", "local", "getSession"]);
  assert.equal(hasSession(), false);
});

test("when the global sign-out throws (for example offline), the local sign-out is still attempted", async () => {
  const { auth, calls } = fakeAuth("throw", "ok");
  assert.equal(await signOut(auth), "local");
  assert.deepEqual(calls, ["global", "getSession", "local", "getSession"]);
});

test("an error after the local session was already cleared still counts as signed out on this device", async () => {
  const { auth, calls, hasSession } = fakeAuth("error", "cleared-then-error");
  assert.equal(await signOut(auth), "local");
  assert.deepEqual(calls, ["global", "getSession", "local", "getSession"]);
  assert.equal(hasSession(), false);
});

test("a global sign-out that cleared the session but reported an error is reported as local only", async () => {
  const { auth, calls } = fakeAuth("cleared-then-error", "ok");
  assert.equal(await signOut(auth), "local");
  assert.deepEqual(calls, ["global", "getSession"]);
});

test("when both sign-outs return errors, a SignOutError says the user is still signed in", async () => {
  const { auth, hasSession } = fakeAuth("error", "error");
  await assert.rejects(
    signOut(auth),
    (e: unknown) => e instanceof SignOutError && e.causes.length === 2 && /still signed in/.test(e.message),
  );
  assert.equal(hasSession(), true);
});

test("when the global sign-out errors and the local one throws, both causes are kept", async () => {
  const { auth } = fakeAuth("error", "throw");
  await assert.rejects(signOut(auth), (e: unknown) => e instanceof SignOutError && e.causes.length === 2);
});

test("a reported success is not trusted if the session is still stored", async () => {
  const { auth, calls, hasSession } = fakeAuth("ok-but-session-kept", "ok-but-session-kept");
  await assert.rejects(signOut(auth), (e: unknown) => e instanceof SignOutError);
  assert.deepEqual(calls, ["global", "getSession", "local", "getSession"]);
  assert.equal(hasSession(), true);
});

test("if the global success left the session behind, the local sign-out clears it", async () => {
  const { auth, hasSession } = fakeAuth("ok-but-session-kept", "ok");
  assert.equal(await signOut(auth), "local");
  assert.equal(hasSession(), false);
});

test("if the session cannot be read afterwards, sign-out is treated as failed", async () => {
  const { auth } = fakeAuth("ok", "ok", { getSessionThrows: true });
  await assert.rejects(signOut(auth), (e: unknown) => e instanceof SignOutError);
});

test("the error message never claims the user was logged out", () => {
  const message = new SignOutError([]).message;
  assert.match(message, /couldn’t log you out/);
  assert.match(message, /still signed in/);
});
