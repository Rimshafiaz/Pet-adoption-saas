import assert from "node:assert/strict";
import { test } from "node:test";

import type { SessionLike } from "@/lib/auth/auth-session";
import { IDLE_LOG_OUT, createLogOutController } from "@/lib/auth/log-out";
import type { SignOutClient } from "@/lib/auth/sign-out";

type Outcome = "ok" | "network-error" | "storage-fails";

function setup(
  outcomes: { global: Outcome; local: Outcome }[],
  options: { getSessionThrows?: boolean; goneOnRecheck?: boolean } = {},
) {
  let attempt = 0;
  let session: SessionLike = { user: { id: "u1" } };
  let sessionChecks = 0;
  const events: string[] = [];
  const synced: SessionLike[] = [];
  const calls: string[] = [];
  const navigations: string[] = [];
  let release: (() => void) | null = null;
  let hold = false;

  const auth: SignOutClient = {
    async signOut(opts) {
      const scope = opts?.scope ?? "global";
      calls.push(scope);
      if (hold) await new Promise<void>((resolve) => (release = resolve));
      const outcome = (outcomes[attempt] ?? outcomes.at(-1)!)[scope === "local" ? "local" : "global"];
      if (scope === "local") {
        events.push("SIGNED_OUT");
        if (outcome !== "storage-fails") session = null;
      }
      if (outcome === "ok") {
        if (scope === "global") events.push("SIGNED_OUT");
        session = null;
        return { error: null };
      }
      return { error: new TypeError("Failed to fetch") };
    },
    async getSession() {
      sessionChecks++;
      if (options.getSessionThrows) throw new Error("storage unavailable");
      if (options.goneOnRecheck && sessionChecks > 2) return { data: { session: null } };
      return { data: { session } };
    },
  };

  const controller = createLogOutController({
    connect: () => {
      attempt = calls.filter((c) => c === "global").length;
      return auth;
    },
    navigate: (to) => navigations.push(to),
    syncSession: (stored) => synced.push(stored),
  });
  const phases: string[] = [];
  controller.subscribe(() => phases.push(controller.getSnapshot().phase));

  return {
    controller,
    calls,
    navigations,
    phases,
    signedIn: () => session !== null,
    events,
    synced,
    holdNext: () => (hold = true),
    release: () => {
      hold = false;
      release?.();
    },
  };
}

const STILL_SIGNED_IN = "We couldn’t log you out. You’re still signed in on this device.";

test("a successful log-out goes to the destination", async () => {
  const t = setup([{ global: "ok", local: "ok" }]);
  await t.controller.logOut("/login");
  assert.deepEqual(t.navigations, ["/login"]);
  assert.deepEqual(t.controller.getSnapshot(), { phase: "signed-out", error: null });
  assert.deepEqual(t.phases, ["pending", "signed-out"]);
});

test("partial failure: the server revoke fails but this device is signed out, so the app leaves", async () => {
  const t = setup([{ global: "network-error", local: "network-error" }]);
  await t.controller.logOut("/");
  assert.equal(t.signedIn(), false);
  assert.deepEqual(t.navigations, ["/"]);
  assert.equal(t.controller.getSnapshot().error, null);
});

test("full failure: the session can't be removed, so the user is told honestly they're still signed in", async () => {
  const t = setup([{ global: "network-error", local: "storage-fails" }]);
  await t.controller.logOut("/login");
  assert.equal(t.signedIn(), true);
  assert.deepEqual(t.navigations, []);
  assert.deepEqual(t.controller.getSnapshot(), { phase: "failed", error: STILL_SIGNED_IN });
});

test("a retry after a failure clears the error while it runs, then signs out", async () => {
  const t = setup([
    { global: "network-error", local: "storage-fails" },
    { global: "ok", local: "ok" },
  ]);
  await t.controller.logOut("/login");
  await t.controller.logOut("/login");
  assert.deepEqual(t.phases, ["pending", "failed", "pending", "signed-out"]);
  assert.deepEqual(t.navigations, ["/login"]);
  assert.equal(t.controller.getSnapshot().error, null);
});

test("a retry that fails again shows the error again", async () => {
  const t = setup([{ global: "network-error", local: "storage-fails" }]);
  await t.controller.logOut("/login");
  await t.controller.logOut("/login");
  assert.deepEqual(t.phases, ["pending", "failed", "pending", "failed"]);
  assert.equal(t.controller.getSnapshot().error, STILL_SIGNED_IN);
  assert.equal(t.signedIn(), true);
});

test("dismissing only clears the message; it signs nothing out and calls nothing", async () => {
  const t = setup([{ global: "network-error", local: "storage-fails" }]);
  await t.controller.logOut("/login");
  const callsBefore = t.calls.length;
  t.controller.dismiss();
  assert.equal(t.controller.getSnapshot(), IDLE_LOG_OUT);
  assert.equal(t.calls.length, callsBefore);
  assert.equal(t.signedIn(), true);
  assert.deepEqual(t.navigations, []);
});

test("dismiss does nothing while a log-out is running or after it succeeded", { timeout: 2000 }, async () => {
  const t = setup([{ global: "ok", local: "ok" }]);
  t.holdNext();
  const running = t.controller.logOut("/login");
  t.controller.dismiss();
  assert.equal(t.controller.getSnapshot().phase, "pending");
  t.release();
  await running;
  t.controller.dismiss();
  assert.equal(t.controller.getSnapshot().phase, "signed-out");
});

test("clicks from several buttons while a log-out is running start only one", { timeout: 2000 }, async () => {
  const t = setup([{ global: "ok", local: "ok" }]);
  t.holdNext();
  const first = t.controller.logOut("/");
  const second = t.controller.logOut("/login");
  const third = t.controller.logOut("/login");
  t.release();
  await Promise.all([first, second, third]);
  assert.deepEqual(t.calls, ["global"]);
  assert.deepEqual(t.navigations, ["/"]);
});

test("after a successful log-out, further clicks do nothing", async () => {
  const t = setup([{ global: "ok", local: "ok" }]);
  await t.controller.logOut("/login");
  await t.controller.logOut("/");
  assert.deepEqual(t.calls, ["global"]);
  assert.deepEqual(t.navigations, ["/login"]);
});

test("an early SIGNED_OUT event doesn't hide a session that is still stored: the state is resynced and the error shown", async () => {
  const t = setup([{ global: "network-error", local: "storage-fails" }]);
  await t.controller.logOut("/login");
  assert.ok(t.events.includes("SIGNED_OUT"));
  assert.equal(t.signedIn(), true);
  assert.deepEqual(t.synced, [{ user: { id: "u1" } }]);
  assert.deepEqual(t.navigations, []);
  assert.deepEqual(t.controller.getSnapshot(), { phase: "failed", error: STILL_SIGNED_IN });
});

test("if the stored session is gone by the time the failure is re-checked, it is a real sign-out", async () => {
  const t = setup([{ global: "network-error", local: "storage-fails" }], { goneOnRecheck: true });
  await t.controller.logOut("/login");
  assert.deepEqual(t.navigations, ["/login"]);
  assert.deepEqual(t.synced, []);
  assert.equal(t.controller.getSnapshot().phase, "signed-out");
});

test("a successful log-out never resyncs the session", async () => {
  const t = setup([{ global: "network-error", local: "network-error" }]);
  await t.controller.logOut("/login");
  assert.deepEqual(t.synced, []);
});

test("if the session can't even be checked, the failure is reported rather than guessed away", async () => {
  const t = setup([{ global: "network-error", local: "storage-fails" }], { getSessionThrows: true });
  await t.controller.logOut("/login");
  assert.deepEqual(t.controller.getSnapshot(), { phase: "failed", error: STILL_SIGNED_IN });
  assert.deepEqual(t.navigations, []);
  assert.deepEqual(t.synced, []);
});

test("an unexpected error from the client is still shown as the standard message", async () => {
  const controller = createLogOutController({
    connect: () => {
      throw new Error("client could not be created");
    },
    navigate: () => assert.fail("must not navigate"),
    syncSession: () => assert.fail("nothing to resync"),
  });
  await controller.logOut("/login");
  assert.deepEqual(controller.getSnapshot(), { phase: "failed", error: STILL_SIGNED_IN });
});
