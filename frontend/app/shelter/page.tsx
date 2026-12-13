"use client";

import { ButtonLink } from "@/components/ui/button";
import { PageHeading } from "@/components/ui/states";
import { useReadyUser } from "@/lib/account/account-context";

export default function ShelterHomePage() {
  const user = useReadyUser();
  return (
    <div className="max-w-2xl">
      <PageHeading title={user.display_name} />
      {user.shelter && <p className="mt-0 mb-6 text-lg text-ink-2">{user.shelter.city}</p>}
      <ButtonLink href="/me" variant="secondary">
        My account
      </ButtonLink>
    </div>
  );
}
