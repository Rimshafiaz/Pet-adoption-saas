"use client";

import { AdopterPetList } from "@/components/adopter/adopter-pet-list";
import { useAdopterList } from "@/components/adopter/use-adopter-list";
import { ButtonLink } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingState, PageHeading } from "@/components/ui/states";
import { api } from "@/lib/api/client";

const load = () => api.myAdoptedPets();

export default function AdoptedPetsPage() {
  const { state, retry } = useAdopterList(load, "/me/adopted");
  return (
    <div className="grid gap-5">
      <PageHeading title="Adopted pets" />
      {state.kind === "loading" && <LoadingState label="Loading your adopted pets…" />}
      {state.kind === "error" && (
        <ErrorState
          className="max-w-xl"
          title="Couldn’t load your adopted pets"
          message={state.message}
          onRetry={retry}
        />
      )}
      {state.kind === "ready" && state.items.length === 0 && (
        <EmptyState
          className="max-w-xl"
          title="No adopted pets yet"
          action={
            <ButtonLink href="/pets" variant="primary">
              Browse pets
            </ButtonLink>
          }
        >
          Once a shelter completes your adoption, your pet will appear here.
        </EmptyState>
      )}
      {state.kind === "ready" && state.items.length > 0 && <AdopterPetList pets={state.items} />}
    </div>
  );
}
