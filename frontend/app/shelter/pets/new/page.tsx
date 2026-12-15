"use client";

import { useRouter } from "next/navigation";

import { PetForm } from "@/components/shelter/pet-form";
import { BackLink } from "@/components/ui/back-link";
import { PageHeading } from "@/components/ui/states";
import { api } from "@/lib/api/client";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import { buildPetCreate, EMPTY_PET_FORM } from "@/lib/shelter/pet-form";

export default function NewPetPage() {
  const router = useRouter();
  return (
    <div className="max-w-3xl">
      <p className="m-0 mb-5">
        <BackLink href="/shelter/pets">Your pets</BackLink>
      </p>
      <PageHeading title="Add a pet" />
      <p className="m-0 -mt-2 mb-8 text-lead text-ink-2">You can add photos and health records after saving.</p>
      <PetForm
        initial={EMPTY_PET_FORM}
        submitLabel="Save pet"
        pendingLabel="Saving…"
        onSignedOut={() => reloadAt(loginHref("/shelter/pets/new"))}
        onSubmit={async (values) => {
          const pet = await api.createPet(buildPetCreate(values));
          router.push(`/shelter/pets/${pet.id}?created=1`);
          return { navigating: true };
        }}
      />
    </div>
  );
}
