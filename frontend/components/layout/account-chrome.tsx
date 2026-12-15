"use client";

import type { ReactNode } from "react";

import { AccountProvider, useAccount } from "@/lib/account/account-context";
import type { AccountState } from "@/lib/account/guard";
import { PendingCountProvider, usePendingCount } from "@/lib/shelter/pending-count";

import { HeaderBar } from "./header-bar";
import { HeaderNav, type NavLink } from "./header-nav";

export const MAIN_CLASS = "page-container flex-1 py-[clamp(2rem,1rem+5vw,3rem)]";

export const PUBLIC_LINKS: NavLink[] = [{ href: "/pets", label: "Browse pets" }];

export const ADOPTER_LINKS: NavLink[] = [
  { href: "/pets", label: "Browse pets" },
  { href: "/me/applications", label: "Applications" },
  { href: "/me/favourites", label: "Favourites" },
  { href: "/me/adopted", label: "Adopted pets" },
];

export function shelterLinks(pending: number | null): NavLink[] {
  const count = pending ? { count: pending, countLabel: `${pending} pending` } : {};
  return [
    { href: "/shelter", label: "Dashboard", exact: true },
    { href: "/shelter/pets", label: "Pets" },
    { href: "/shelter/applications", label: "Applications", ...count },
    { href: "/pets", label: "Browse pets" },
  ];
}

export function navFor(state: AccountState, signedIn: boolean | null, pending: number | null) {
  if (state.status === "ready" && state.user.role === "shelter") {
    return { links: shelterLinks(pending), wide: true, logOutTo: "/login" };
  }
  if (state.status === "ready") return { links: ADOPTER_LINKS, wide: true, logOutTo: "/" };
  if (signedIn && state.status === "loading") return { links: [], wide: true, logOutTo: "/" };
  return { links: PUBLIC_LINKS, wide: false, logOutTo: "/" };
}

function isShelter(state: AccountState) {
  return state.status === "ready" && state.user.role === "shelter";
}

function RoleNav({ signedIn }: { signedIn: boolean | null }) {
  const { state } = useAccount();
  const { count } = usePendingCount();
  const effectiveSignedIn = state.status === "signed-out" ? false : signedIn;
  const nav = navFor(state, effectiveSignedIn, count);
  return <HeaderNav signedIn={effectiveSignedIn} links={nav.links} wide={nav.wide} logOutTo={nav.logOutTo} />;
}

function RoleNavWithCount({ signedIn }: { signedIn: boolean | null }) {
  const { state } = useAccount();
  return (
    <PendingCountProvider enabled={isShelter(state)}>
      <RoleNav signedIn={signedIn} />
    </PendingCountProvider>
  );
}

export function SiteNav({ signedIn }: { signedIn: boolean | null }) {
  return (
    <AccountProvider>
      <RoleNavWithCount signedIn={signedIn} />
    </AccountProvider>
  );
}

export function AccountChrome({ children }: { children: ReactNode }) {
  const { state } = useAccount();
  return (
    <PendingCountProvider enabled={isShelter(state)}>
      <HeaderBar>
        <RoleNav signedIn={state.status !== "signed-out"} />
      </HeaderBar>
      <main id="main" className={MAIN_CLASS}>
        {children}
      </main>
    </PendingCountProvider>
  );
}
