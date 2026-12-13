"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";

import { ErrorState, LoadingState } from "@/components/ui/states";
import { useAccount } from "@/lib/account/account-context";
import { guardDecision, guardDuringLogOut, type PageKind } from "@/lib/account/guard";
import type { UserRole } from "@/lib/api/types";
import { useLogOut } from "@/lib/auth/session";
import { cx } from "@/lib/cx";

export function RequireAccount({
  kind = "account",
  role,
  className,
  children,
}: {
  kind?: PageKind;
  role?: UserRole;
  className?: string;
  children: ReactNode;
}) {
  const { state, retry } = useAccount();
  const pathname = usePathname();
  const router = useRouter();
  const { phase } = useLogOut();
  const decision = guardDuringLogOut(guardDecision(state, { pathname, kind, role }), state, phase);
  const loggingOut = phase === "pending" || phase === "signed-out";
  const target = decision.action === "redirect" ? decision.to : null;

  useEffect(() => {
    if (target) router.replace(target);
  }, [target, router]);

  if (decision.action === "render") return children;
  if (decision.action === "error") {
    return (
      <div className={className}>
        <ErrorState title="Couldn’t load your account" message={decision.message} onRetry={retry} />
      </div>
    );
  }
  return (
    <div className={cx(className)}>
      <LoadingState label={target ? "Redirecting…" : loggingOut ? "Logging out…" : "Loading your account…"} />
    </div>
  );
}
