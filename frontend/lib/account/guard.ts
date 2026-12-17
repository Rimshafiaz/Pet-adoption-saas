import { isUnauthenticated, needsOnboarding } from "@/lib/api/auth-errors";
import { ApiError } from "@/lib/api/request";
import type { UserRead, UserRole } from "@/lib/api/types";
import { loginHref, safeNext } from "@/lib/auth/redirect";
import type { LogOutPhase } from "@/lib/auth/log-out";
import { ONBOARDING_PATH, requiredRoleFor, roleHome, underPrefix } from "@/lib/auth/routes";

export type AccountState =
  | { status: "loading" }
  | { status: "signed-out" }
  | { status: "needs-onboarding" }
  | { status: "ready"; user: UserRead }
  | { status: "error"; message: string };

export function accountStateFromError(error: unknown): AccountState {
  if (isUnauthenticated(error)) return { status: "signed-out" };
  if (needsOnboarding(error)) return { status: "needs-onboarding" };
  if (error instanceof ApiError) return { status: "error", message: error.message };
  return { status: "error", message: "Something went wrong. Please try again." };
}

export type PageKind = "account" | "onboarding";

export type GuardDecision =
  { action: "wait" } | { action: "render" } | { action: "error"; message: string } | { action: "redirect"; to: string };

export function guardDecision(
  state: AccountState,
  page: { pathname: string; kind: PageKind; role?: UserRole },
): GuardDecision {
  switch (state.status) {
    case "loading":
      return { action: "wait" };
    case "error":
      return { action: "error", message: state.message };
    case "signed-out":
      return { action: "redirect", to: loginHref(page.pathname) };
    case "needs-onboarding":
      return page.kind === "onboarding" ? { action: "render" } : { action: "redirect", to: ONBOARDING_PATH };
    case "ready": {
      const role = state.user.role;
      if (page.kind === "onboarding") return { action: "redirect", to: roleHome(role) };
      const required = page.role ?? requiredRoleFor(page.pathname);
      if (required && required !== role) return { action: "redirect", to: roleHome(role) };
      return { action: "render" };
    }
  }
}

export function guardDuringLogOut(decision: GuardDecision, state: AccountState, phase: LogOutPhase): GuardDecision {
  const logOutNavigates = phase === "pending" || phase === "signed-out";
  return logOutNavigates && state.status === "signed-out" ? { action: "wait" } : decision;
}

export function destinationAfterSignIn(state: AccountState, next: string | null): string | null {
  if (state.status === "needs-onboarding") return ONBOARDING_PATH;
  if (state.status !== "ready") return null;
  const role = state.user.role;
  const home = roleHome(role);
  if (!next) return home;
  const target = safeNext(next, home);
  const path = new URL(target, "http://localhost").pathname;
  if (path === "/") return home;
  if (role === "shelter" && !underPrefix(path, home)) return home;
  const required = requiredRoleFor(path);
  if (required && required !== role) return home;
  if (new URL(target, "http://localhost").pathname === ONBOARDING_PATH) return home;
  return target;
}
