import type { UserRole } from "@/lib/api/types";
import { loginHref, safeNext } from "@/lib/auth/redirect";

export const PROTECTED_PREFIXES = ["/me", "/onboarding", "/shelter"] as const;
export const AUTH_PAGES = ["/login", "/signup"] as const;
export const ONBOARDING_PATH = "/onboarding";

const ROLE_AREAS: { prefix: string; role: UserRole }[] = [
  { prefix: "/shelter", role: "shelter" },
  { prefix: "/me/applications", role: "adopter" },
  { prefix: "/me/favourites", role: "adopter" },
  { prefix: "/me/adopted", role: "adopter" },
];

const APPLY_PAGE = /^\/pets\/[^/]+\/apply\/?$/;

export function applyHref(petId: string): string {
  return `/pets/${encodeURIComponent(petId)}/apply`;
}

const ROLE_HOMES: Record<UserRole, string> = { adopter: "/me", shelter: "/shelter" };

export function underPrefix(pathname: string, prefix: string): boolean {
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

export function isProtected(pathname: string): boolean {
  return PROTECTED_PREFIXES.some((prefix) => underPrefix(pathname, prefix)) || APPLY_PAGE.test(pathname);
}

export function isAuthPage(pathname: string): boolean {
  return AUTH_PAGES.some((page) => pathname === page);
}

export function requiredRoleFor(pathname: string): UserRole | null {
  if (APPLY_PAGE.test(pathname)) return "adopter";
  return ROLE_AREAS.find((area) => underPrefix(pathname, area.prefix))?.role ?? null;
}

export function roleHome(role: UserRole): string {
  return ROLE_HOMES[role];
}

export function homeAfterRegistration(role: UserRole): string {
  return role === "adopter" ? "/pets" : roleHome(role);
}

export type ProxyDecision = { action: "next" } | { action: "redirect"; to: string };

export function proxyDecision(input: {
  pathname: string;
  search: string;
  signedIn: boolean;
  next: string | null;
}): ProxyDecision {
  const { pathname, search, signedIn, next } = input;
  if (!signedIn && isProtected(pathname)) {
    return { action: "redirect", to: loginHref(`${pathname}${search}`) };
  }
  if (signedIn && isAuthPage(pathname)) {
    return { action: "redirect", to: safeNext(next) };
  }
  return { action: "next" };
}
