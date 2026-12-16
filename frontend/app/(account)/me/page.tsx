"use client";

import { useState } from "react";

import { ShelterDetailsForm } from "@/components/account/shelter-details-form";
import { Button, ButtonLink } from "@/components/ui/button";
import { PageHeading } from "@/components/ui/states";
import { useAccount, useReadyUser } from "@/lib/account/account-context";
import { shelterProfileIncomplete } from "@/lib/account/shelter-profile";
import type { UserRead } from "@/lib/api/types";
import { roleHome } from "@/lib/auth/routes";
import { useLogOut } from "@/lib/auth/session";

export default function MePage() {
  const user = useReadyUser();
  const { replaceUser } = useAccount();
  const { logOut, phase } = useLogOut();
  const pending = phase === "pending" || phase === "signed-out";
  const [editing, setEditing] = useState(false);
  const [saved, setSaved] = useState(false);
  const incomplete = shelterProfileIncomplete(user.shelter);

  return (
    <div className="mx-auto w-full max-w-[52rem]">
      <PageHeading title="My account" />
      {saved && !editing && (
        <p role="status" className="m-0 mb-5 rounded-control bg-sage/25 px-4 py-3 text-small font-bold text-sage-ink">
          Your shelter details are saved. Adopters now see them on your pets.
        </p>
      )}
      {incomplete && !editing && (
        <p className="m-0 mb-5 rounded-control bg-yellow-tint px-4 py-3 text-small text-ink">
          <strong>Complete your shelter details.</strong> Add your street address, contact phone and contact email so
          adopters can reach you.
        </p>
      )}
      <div className="rounded-card border-t-4 border-yellow bg-paper px-[clamp(1.25rem,0.75rem+2vw,2.5rem)] py-[clamp(0.5rem,0.25rem+1vw,1rem)]">
        {editing ? (
          <div className="py-5">
            <ShelterDetailsForm
              user={user}
              onCancel={() => setEditing(false)}
              onSaved={(updated) => {
                replaceUser(updated);
                setEditing(false);
                setSaved(true);
              }}
            />
          </div>
        ) : (
          <dl className="m-0 grid sm:grid-cols-[11rem_minmax(0,1fr)] sm:gap-x-8">
            {rows(user).map(([term, value]) => (
              <div
                key={term}
                className="grid gap-1 border-t border-rule py-5 first:border-t-0 sm:col-span-2 sm:grid-cols-subgrid sm:items-baseline"
              >
                <dt className="text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">{term}</dt>
                <dd className={`m-0 min-w-0 text-lead [overflow-wrap:anywhere] ${value ? "font-semibold" : "text-ink-2"}`}>
                  {value ?? "Not given yet"}
                </dd>
              </div>
            ))}
          </dl>
        )}
      </div>
      {!editing && (
        <div className="mt-8 flex flex-wrap gap-3">
          {user.role === "shelter" && (
            <>
              <Button
                variant="primary"
                onClick={() => {
                  setSaved(false);
                  setEditing(true);
                }}
              >
                Edit shelter details
              </Button>
              <ButtonLink href={roleHome("shelter")} variant="dark">
                Go to dashboard
              </ButtonLink>
            </>
          )}
          <Button variant="secondary" onClick={() => logOut("/login")} disabled={pending}>
            {pending ? "Logging out…" : "Log out"}
          </Button>
        </div>
      )}
    </div>
  );
}

function rows(user: UserRead): [string, string | null][] {
  const shelter = user.shelter;
  const result: [string, string | null][] = [
    [shelter ? "Shelter" : "Name", user.display_name],
    [shelter ? "Sign-in email" : "Email", user.email],
    ["Account", shelter ? "Shelter" : "Adopter"],
  ];
  if (shelter) {
    result.push(
      ["City", shelter.city],
      ["Street address", shelter.address],
      ["Contact phone", shelter.phone],
      ["Contact email", shelter.contact_email],
      ["About", shelter.description],
    );
  }
  return result;
}
