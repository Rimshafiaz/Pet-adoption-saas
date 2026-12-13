import assert from "node:assert/strict";
import { test } from "node:test";

import { UNKNOWN_SESSION, createAuthSessionStore, type AuthEventSource } from "@/lib/auth/auth-session";

function fakeSource() {
  let callback: ((event: string, session: { user: { id: string } } | null) => void) | null = null;
  const counts = { subscribed: 0, unsubscribed: 0 };
  const source: AuthEventSource = {
    onAuthStateChange(cb) {
      counts.subscribed++;
      callback = cb;
      return {
        data: {
          subscription: {
            unsubscribe() {
              counts.unsubscribed++;
              callback = null;
            },
          },
        },
      };
    },
  };
  const emit = (event: string, userId: string | null) => callback?.(event, userId ? { user: { id: userId } } : null);
  return { source, emit, counts, connected: () => callback !== null };
}

test("the session is unknown until Supabase reports it, and nothing connects before someone subscribes", () => {
  let connects = 0;
  const { source } = fakeSource();
  const store = createAuthSessionStore(() => {
    connects++;
    return source;
  });
  assert.equal(store.getSnapshot(), UNKNOWN_SESSION);
  assert.equal(connects, 0);
});

test("the initial session decides signed in or signed out", () => {
  for (const [userId, status] of [
    ["u1", "signed-in"],
    [null, "signed-out"],
  ] as const) {
    const { source, emit } = fakeSource();
    const store = createAuthSessionStore(() => source);
    store.subscribe(() => {});
    emit("INITIAL_SESSION", userId);
    assert.deepEqual(store.getSnapshot(), { status, userId });
  }
});

test("sign-in and sign-out events switch the state and notify subscribers", () => {
  const { source, emit } = fakeSource();
  const store = createAuthSessionStore(() => source);
  const seen: string[] = [];
  store.subscribe(() => seen.push(store.getSnapshot().status));
  emit("INITIAL_SESSION", null);
  emit("SIGNED_IN", "u1");
  emit("SIGNED_OUT", null);
  assert.deepEqual(seen, ["signed-out", "signed-in", "signed-out"]);
});

test("token refreshes, user updates and repeated sign-in events for the same user change nothing", () => {
  const { source, emit } = fakeSource();
  const store = createAuthSessionStore(() => source);
  let notified = 0;
  store.subscribe(() => notified++);
  emit("INITIAL_SESSION", "u1");
  const first = store.getSnapshot();
  emit("TOKEN_REFRESHED", "u1");
  emit("USER_UPDATED", "u1");
  emit("SIGNED_IN", "u1");
  assert.equal(notified, 1);
  assert.equal(store.getSnapshot(), first);
});

test("a sign-in as a different user is a new session", () => {
  const { source, emit } = fakeSource();
  const store = createAuthSessionStore(() => source);
  let notified = 0;
  store.subscribe(() => notified++);
  emit("INITIAL_SESSION", "u1");
  emit("SIGNED_IN", "u2");
  assert.equal(notified, 2);
  assert.deepEqual(store.getSnapshot(), { status: "signed-in", userId: "u2" });
});

test("many subscribers share one Supabase listener, which is removed with the last subscriber", () => {
  const { source, counts, connected } = fakeSource();
  const store = createAuthSessionStore(() => source);
  const a = store.subscribe(() => {});
  const b = store.subscribe(() => {});
  assert.equal(counts.subscribed, 1);
  a();
  assert.equal(connected(), true);
  b();
  assert.equal(counts.unsubscribed, 1);
  assert.equal(connected(), false);
});

test("Strict Mode's subscribe, unsubscribe, subscribe leaves exactly one live listener", () => {
  const { source, emit, counts } = fakeSource();
  const store = createAuthSessionStore(() => source);
  let calls = 0;
  const listener = () => calls++;
  store.subscribe(listener)();
  store.subscribe(listener);
  assert.equal(counts.subscribed - counts.unsubscribed, 1);
  emit("INITIAL_SESSION", "u1");
  assert.equal(calls, 1);
});

test("unsubscribed listeners are no longer notified", () => {
  const { source, emit } = fakeSource();
  const store = createAuthSessionStore(() => source);
  let calls = 0;
  store.subscribe(() => {});
  store.subscribe(() => calls++)();
  emit("SIGNED_IN", "u1");
  assert.equal(calls, 0);
});

test("sync corrects the state from the stored session, notifying only on a real change", () => {
  const { source, emit } = fakeSource();
  const store = createAuthSessionStore(() => source);
  let notified = 0;
  store.subscribe(() => notified++);
  emit("INITIAL_SESSION", "u1");
  emit("SIGNED_OUT", null);
  store.sync({ user: { id: "u1" } });
  assert.deepEqual(store.getSnapshot(), { status: "signed-in", userId: "u1" });
  store.sync({ user: { id: "u1" } });
  assert.equal(notified, 3);
});
