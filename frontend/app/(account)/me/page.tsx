"use client";

import { Button, ButtonLink } from "@/components/ui/button";
import { PageHeading } from "@/components/ui/states";
import { useReadyUser } from "@/lib/account/account-context";
import type { UserRead } from "@/lib/api/types";
import { roleHome } from "@/lib/auth/routes";
import { useLogOut } from "@/lib/auth/session";

export default function MePage() {
  const user = useReadyUser();
  const { logOut, phase } = useLogOut();
  const pending = phase === "pending" || phase === "signed-out";

  return (
    <div className="mx-auto w-full max-w-[52rem]">
      <PageHeading title="My account" />
      <dl className="m-0 grid rounded-card border-t-4 border-yellow bg-paper px-[clamp(1.25rem,0.75rem+2vw,2.5rem)] py-[clamp(0.5rem,0.25rem+1vw,1rem)] sm:grid-cols-[11rem_minmax(0,1fr)] sm:gap-x-8">
        {rows(user).map(([term, value]) => (
          <div
            key={term}
            className="grid gap-1 border-t border-rule py-5 first:border-t-0 sm:col-span-2 sm:grid-cols-subgrid sm:items-baseline"
          >
            <dt className="text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">{term}</dt>
            <dd className="m-0 min-w-0 text-item font-semibold [overflow-wrap:anywhere]">{value}</dd>
          </div>
        ))}
      </dl>
      <div className="mt-8 flex flex-wrap gap-3">
        {user.role === "shelter" && (
          <ButtonLink href={roleHome("shelter")} variant="dark">
            Go to dashboard
          </ButtonLink>
        )}
        <Button variant="secondary" onClick={() => logOut("/login")} disabled={pending}>
          {pending ? "Logging out…" : "Log out"}
        </Button>
      </div>
    </div>
  );
}

function rows(user: UserRead): [string, string][] {
  const result: [string, string][] = [
    [user.role === "shelter" ? "Shelter" : "Name", user.display_name],
    ["Email", user.email],
    ["Account", user.role === "shelter" ? "Shelter" : "Adopter"],
  ];
  if (user.shelter) {
    result.push(["City", user.shelter.city]);
    if (user.shelter.phone) result.push(["Phone", user.shelter.phone]);
  }
  return result;
}
