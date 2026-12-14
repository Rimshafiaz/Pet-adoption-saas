"use client";

import type { ReactNode } from "react";

import { LogOutFailure } from "@/components/account/log-out-failure";
import { RequireAccount } from "@/components/account/require-account";
import { ShelterShell } from "@/components/layout/shelter-shell";
import { Button } from "@/components/ui/button";
import { useReadyUser } from "@/lib/account/account-context";
import { useLogOut } from "@/lib/auth/session";

const ITEMS = [
  { href: "/shelter", label: "Home", exact: true },
  { href: "/shelter/pets", label: "Pets" },
  { href: "/me", label: "My account" },
];

export function ShelterArea({ children }: { children: ReactNode }) {
  return (
    <RequireAccount role="shelter" className="mx-auto w-full max-w-xl px-gutter py-8">
      <Shell>{children}</Shell>
    </RequireAccount>
  );
}

function Shell({ children }: { children: ReactNode }) {
  const user = useReadyUser();
  const { logOut: logOutTo, phase, error, dismiss } = useLogOut();
  const pending = phase === "pending" || phase === "signed-out";
  const logOut = () => logOutTo("/login");
  return (
    <ShelterShell
      organisation={user.display_name}
      detail={user.shelter?.city}
      items={ITEMS}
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
