import assert from "node:assert/strict";
import { test } from "node:test";

import { AuthApiError, AuthRetryableFetchError, AuthWeakPasswordError } from "@supabase/auth-js";

import { PASSWORD_MIN_LENGTH, classifySignUp, classifySignUpError, validateAccount } from "@/lib/auth/sign-up";

const user = (identities: unknown[] | null = [{}]) => ({ identities });

test("a sign-up that returns a session continues to onboarding", () => {
  assert.deepEqual(classifySignUp({ data: { session: { access_token: "t" }, user: user() }, error: null }), { kind: "signed-in" });
});

test("no session (email confirmation on) shows the check-your-email screen", () => {
  assert.deepEqual(classifySignUp({ data: { session: null, user: user() }, error: null }), { kind: "check-email" });
});

test("Supabase's disguised existing account (no identities) looks the same as a new one, so it reveals nothing", () => {
  assert.deepEqual(classifySignUp({ data: { session: null, user: user([]) }, error: null }), { kind: "check-email" });
});

test("a weak password is reported on the password field with Supabase's message", () => {
  const outcome = classifySignUp({
    data: { session: null, user: null },
    error: new AuthWeakPasswordError("Password should be at least 8 characters.", 422, ["length"]),
  });
  assert.deepEqual(outcome, { kind: "error", field: "password", message: "Password should be at least 8 characters." });
});

test("an existing account (confirmation off) is reported on the email field", () => {
  for (const code of ["user_already_exists", "email_exists"]) {
    const outcome = classifySignUpError(new AuthApiError("User already registered", 422, code));
    assert.equal(outcome.kind === "error" && outcome.field, "email");
  }
});

test("rate limits, invalid emails, closed sign-ups and network failures get clear messages", () => {
  assert.match(String((classifySignUpError(new AuthApiError("x", 429, "over_email_send_rate_limit")) as { message: string }).message), /Too many attempts/);
  assert.match(String((classifySignUpError(new AuthApiError("x", 429, undefined)) as { message: string }).message), /Too many attempts/);
  assert.deepEqual(classifySignUpError(new AuthApiError("bad", 400, "email_address_invalid")), {
    kind: "error",
    field: "email",
    message: "Enter a valid email address.",
  });
  assert.match(String((classifySignUpError(new AuthApiError("x", 422, "signup_disabled")) as { message: string }).message), /closed/);
  assert.match(String((classifySignUpError(new AuthRetryableFetchError("Failed to fetch", 0)) as { message: string }).message), /Could not reach/);
  assert.match(String((classifySignUpError(new TypeError("Failed to fetch")) as { message: string }).message), /Could not reach/);
});

test("unknown errors keep their message, and values without one get a generic message", () => {
  assert.deepEqual(classifySignUpError(new AuthApiError("Something odd", 500, "unexpected_failure")), { kind: "error", message: "Something odd" });
  assert.deepEqual(classifySignUpError(null), { kind: "error", message: "Sign-up failed. Please try again." });
  assert.deepEqual(classifySignUpError("nope"), { kind: "error", message: "Sign-up failed. Please try again." });
});

test("an error wins over a session in the same result", () => {
  const outcome = classifySignUp({ data: { session: {}, user: user() }, error: new AuthApiError("x", 500, undefined) });
  assert.equal(outcome.kind, "error");
});

test("account fields are checked before contacting Supabase", () => {
  assert.deepEqual(validateAccount("", ""), { email: "This field is required", password: "This field is required" });
  assert.deepEqual(validateAccount("not-an-email", "x".repeat(PASSWORD_MIN_LENGTH - 1)), {
    email: "Enter a valid email address.",
    password: `Use at least ${PASSWORD_MIN_LENGTH} characters`,
  });
  assert.deepEqual(validateAccount(" person@example.com ", "x".repeat(PASSWORD_MIN_LENGTH)), {});
});

test("passwords are not trimmed: spaces count towards the length", () => {
  assert.deepEqual(validateAccount("a@b.co", " ".repeat(PASSWORD_MIN_LENGTH)), {});
});
