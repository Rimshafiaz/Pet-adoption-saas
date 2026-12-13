"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingState, PageHeading } from "@/components/ui/states";
import { isUnauthenticated, needsOnboarding } from "@/lib/api/auth-errors";
import { api } from "@/lib/api/client";
import type { UserRead } from "@/lib/api/types";
import { loginHref } from "@/lib/auth/redirect";
import { useLogOut } from "@/lib/auth/use-log-out";

type LoadState =
  | { kind: "loading" }
  | { kind: "ready"; profile: UserRead }
  | { kind: "onboarding" }
  | { kind: "error"; message: string };

export default function MePage() {
  const router = useRouter();
  const [state, setState] = useState<LoadState>({ kind: "loading" });

  const load = useCallback(() => {
    let active = true;
    api
      .me()
      .then((profile) => {
        if (active) setState({ kind: "ready", profile });
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (isUnauthenticated(err)) {
          router.replace(loginHref("/me"));
          return;
        }
        if (needsOnboarding(err)) {
          setState({ kind: "onboarding" });
          return;
        }
        setState({
          kind: "error",
          message: err instanceof Error ? err.message : "Could not load your profile",
        });
      });
    return () => {
      active = false;
    };
  }, [router]);

  useEffect(() => load(), [load]);

  function retry() {
    setState({ kind: "loading" });
    load();
  }

  const logOut = useLogOut("/login");

  return (
    <div className="max-w-xl">
      <PageHeading title="My account" />
      {state.kind === "loading" && <LoadingState label="Loading your profile…" />}
      {state.kind === "onboarding" && (
        <EmptyState title="Finish setting up your account">
          Your sign-in worked, but your profile isn’t set up yet. You’ll be able to finish it here soon.
        </EmptyState>
      )}
      {state.kind === "error" && (
        <ErrorState title="Couldn’t load your profile" message={state.message} onRetry={retry} />
      )}
      {logOut.error && (
        <ErrorState title="You’re still signed in" message={logOut.error} onRetry={logOut.logOut} />
      )}
      {state.kind === "ready" && !logOut.error && (
        <dl className="m-0 grid grid-cols-[6rem_minmax(0,1fr)] gap-x-4 rounded-card bg-paper p-5 sm:grid-cols-[8rem_minmax(0,1fr)]">
          {rows(state.profile).map(([term, value]) => (
            <div key={term} className="col-span-2 grid grid-cols-subgrid border-t border-rule py-3 first:border-t-0 first:pt-0 last:pb-0">
              <dt className="font-bold">{term}</dt>
              <dd className="m-0 min-w-0 [overflow-wrap:anywhere]">{value}</dd>
            </div>
          ))}
        </dl>
      )}
      {!logOut.error && (
        <Button variant="secondary" onClick={logOut.logOut} disabled={logOut.pending} className="mt-8">
          {logOut.pending ? "Logging out…" : "Log out"}
        </Button>
      )}
    </div>
  );
}

function rows(profile: UserRead): [string, string][] {
  const result: [string, string][] = [
    ["Name", profile.display_name],
    ["Email", profile.email],
    ["Role", profile.role === "shelter" ? "Shelter" : "Adopter"],
  ];
  if (profile.shelter) result.push(["City", profile.shelter.city]);
  return result;
}
