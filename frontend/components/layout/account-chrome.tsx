"use client";

import type { ReactNode } from "react";

import { useAccount } from "@/lib/account/account-context";
import type { UserRole } from "@/lib/api/types";
import { PendingCountProvider, usePendingCount } from "@/lib/shelter/pending-count";

import { HeaderBar } from "./header-bar";
import { HeaderNav, type NavLink } from "./header-nav";

export const MAIN_CLASS = "page-container flex-1 py-[clamp(2rem,1rem+5vw,3rem)]";

export function shelterLinks(pending: number | null): NavLink[] {
  const count = pending ? { count: pending, countLabel: `${pending} pending` } : {};
  return [
    { href: "/shelter", label: "Dashboard", exact: true },
    { href: "/shelter/pets", label: "Pets" },
    { href: "/shelter/applications", label: "Applications", ...count },
  ];
}

const ADOPTER_LINKS: NavLink[] = [{ href: "/pets", label: "Browse pets" }];

function AccountHeader({ role, signedOut }: { role: UserRole | null; signedOut: boolean }) {
  const { count } = usePendingCount();
  const links = role === "shelter" ? shelterLinks(count) : role === "adopter" ? ADOPTER_LINKS : [];
  return (
    <HeaderBar>
      <HeaderNav signedIn={!signedOut} links={links} logOutTo={role === "shelter" ? "/login" : "/"} />
    </HeaderBar>
  );
}

export function AccountChrome({ children }: { children: ReactNode }) {
  const { state } = useAccount();
  const role = state.status === "ready" ? state.user.role : null;
  return (
    <PendingCountProvider enabled={role === "shelter"}>
      <AccountHeader role={role} signedOut={state.status === "signed-out"} />
      <main id="main" className={MAIN_CLASS}>
        {children}
      </main>
    </PendingCountProvider>
  );
}
