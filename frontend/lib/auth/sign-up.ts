export const PASSWORD_MIN_LENGTH = 8;

type AuthErrorLike = { message?: unknown; code?: unknown; status?: unknown; name?: unknown };

export type SignUpResult = {
  data: { session: unknown; user: { identities?: unknown[] | null } | null };
  error: unknown;
};

export type SignUpOutcome =
  | { kind: "signed-in" }
  | { kind: "check-email" }
  | { kind: "error"; message: string; field?: "email" | "password" };

const RATE_LIMIT_CODES = new Set(["over_email_send_rate_limit", "over_request_rate_limit"]);
const EXISTING_ACCOUNT_CODES = new Set(["user_already_exists", "email_exists"]);

function asAuthError(error: unknown): AuthErrorLike {
  return typeof error === "object" && error !== null ? (error as AuthErrorLike) : {};
}

export function classifySignUpError(error: unknown): SignUpOutcome {
  const { message, code, status, name } = asAuthError(error);
  const text = typeof message === "string" && message ? message : "Sign-up failed. Please try again.";

  if (code === "weak_password") return { kind: "error", field: "password", message: text };
  if (typeof code === "string" && EXISTING_ACCOUNT_CODES.has(code)) {
    return { kind: "error", field: "email", message: "An account with this email already exists. Log in instead." };
  }
  if (code === "email_address_invalid") {
    return { kind: "error", field: "email", message: "Enter a valid email address." };
  }
  if ((typeof code === "string" && RATE_LIMIT_CODES.has(code)) || status === 429) {
    return { kind: "error", message: "Too many attempts. Please wait a moment and try again." };
  }
  if (code === "signup_disabled") return { kind: "error", message: "New sign-ups are currently closed." };
  if (name === "AuthRetryableFetchError" || error instanceof TypeError || status === 0) {
    return { kind: "error", message: "Could not reach the sign-in service. Check your connection and try again." };
  }
  return { kind: "error", message: text };
}

export function classifySignUp(result: SignUpResult): SignUpOutcome {
  if (result.error) return classifySignUpError(result.error);
  if (result.data.session) return { kind: "signed-in" };
  return { kind: "check-email" };
}

export function validateAccount(email: string, password: string): Partial<Record<"email" | "password", string>> {
  const errors: Partial<Record<"email" | "password", string>> = {};
  if (email.trim() === "") errors.email = "This field is required";
  else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) errors.email = "Enter a valid email address.";
  if (password === "") errors.password = "This field is required";
  else if (password.length < PASSWORD_MIN_LENGTH) {
    errors.password = `Use at least ${PASSWORD_MIN_LENGTH} characters`;
  }
  return errors;
}
