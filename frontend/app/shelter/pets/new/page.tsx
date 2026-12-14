"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

import { PetForm } from "@/components/shelter/pet-form";
import { PageHeading } from "@/components/ui/states";
import { api } from "@/lib/api/client";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import { buildPetCreate, EMPTY_PET_FORM } from "@/lib/shelter/pet-form";

export default function NewPetPage() {
  const router = useRouter();
  return (
    <div className="max-w-3xl">
      <p className="m-0 mb-2">
        <Link
          href="/shelter/pets"
          className="inline-flex min-h-11 items-center text-sm font-extrabold underline decoration-2 underline-offset-4 hover:decoration-coral"
        >
          ← Your pets
        </Link>
      </p>
      <PageHeading title="Add a pet" />
      <p className="mt-0 mb-6 text-ink-2">You can add photos and health records after saving.</p>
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
