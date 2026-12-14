"use client";

import type { ReactNode } from "react";

import { LogOutFailure } from "@/components/account/log-out-failure";
import { RequireAccount } from "@/components/account/require-account";
import { ShelterShell, type ShelterNavItem } from "@/components/layout/shelter-shell";
import { Button } from "@/components/ui/button";
import { useReadyUser } from "@/lib/account/account-context";
import { useLogOut } from "@/lib/auth/session";
import { PendingCountProvider, usePendingCount } from "@/lib/shelter/pending-count";

function navItems(pending: number | null): ShelterNavItem[] {
  const count = pending ? { count: pending, countLabel: `${pending} pending` } : {};
  return [
    { href: "/shelter", label: "Home", exact: true },
    { href: "/shelter/pets", label: "Pets" },
    { href: "/shelter/applications", label: "Applications", ...count },
    { href: "/me", label: "My account" },
  ];
}

export function ShelterArea({ children }: { children: ReactNode }) {
  return (
    <RequireAccount role="shelter" className="mx-auto w-full max-w-xl px-gutter py-8">
      <PendingCountProvider>
        <Shell>{children}</Shell>
      </PendingCountProvider>
    </RequireAccount>
  );
}

function Shell({ children }: { children: ReactNode }) {
  const user = useReadyUser();
  const { count } = usePendingCount();
  const { logOut: logOutTo, phase, error, dismiss } = useLogOut();
  const pending = phase === "pending" || phase === "signed-out";
  const logOut = () => logOutTo("/login");
  return (
    <ShelterShell
      organisation={user.display_name}
      detail={user.shelter?.city}
      items={navItems(count)}
      footer={
        <Button variant="quiet" size="sm" onClick={logOut} disabled={pending}>
          {pending ? "Logging out…" : "Log out"}
        </Button>
      }
    >
      {error && (
        <LogOutFailure
          message={error}
          pending={pending}
          onRetry={logOut}
          onDismiss={dismiss}
          className="mb-6 rounded-card px-4 py-3"
        />
      )}
      {children}
    </ShelterShell>
  );
}
