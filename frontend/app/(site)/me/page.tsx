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
    <div className="max-w-xl">
      <PageHeading title="My account" />
      <dl className="m-0 grid grid-cols-[6rem_minmax(0,1fr)] gap-x-4 rounded-card bg-paper p-5 sm:grid-cols-[8rem_minmax(0,1fr)]">
        {rows(user).map(([term, value]) => (
          <div
            key={term}
            className="col-span-2 grid grid-cols-subgrid border-t border-rule py-3 first:border-t-0 first:pt-0 last:pb-0"
          >
            <dt className="font-bold">{term}</dt>
            <dd className="m-0 min-w-0 [overflow-wrap:anywhere]">{value}</dd>
          </div>
        ))}
      </dl>
      <div className="mt-8 flex flex-wrap gap-3">
        {user.role === "shelter" && (
          <ButtonLink href={roleHome("shelter")} variant="dark">
            Go to your shelter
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
