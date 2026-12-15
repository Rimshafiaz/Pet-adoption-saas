"use client";

import { useState } from "react";

import { AdopterPetList } from "@/components/adopter/adopter-pet-list";
import { useAdopterList } from "@/components/adopter/use-adopter-list";
import { Button, ButtonLink } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingState, PageHeading } from "@/components/ui/states";
import { adopterFailure } from "@/lib/adopter/applications";
import { api } from "@/lib/api/client";
import type { PetRead } from "@/lib/api/types";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";

const load = () => api.myFavourites();

function focusHeading() {
  const heading = document.querySelector<HTMLElement>("main h1");
  heading?.setAttribute("tabindex", "-1");
  heading?.focus();
}
const PATH = "/me/favourites";

export default function FavouritesPage() {
  const { state, reload, retry } = useAdopterList(load, PATH);
  const [removing, setRemoving] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ tone: "status" | "alert"; text: string } | null>(null);

  async function remove(pet: PetRead) {
    setRemoving(pet.id);
    setNotice(null);
    try {
      await api.removeFavourite(pet.id);
      setNotice({ tone: "status", text: `${pet.name} was removed from your favourites.` });
      reload();
      focusHeading();
    } catch (error) {
      const failure = adopterFailure(error);
      if (failure.kind === "signed-out") return reloadAt(loginHref(PATH));
      if (failure.kind === "onboarding") return reloadAt("/onboarding");
      if (failure.kind === "not-found") reload();
      setNotice({
        tone: "alert",
        text:
          failure.kind === "not-found"
            ? `${pet.name} is no longer listed. The list has been refreshed.`
            : failure.kind === "message"
              ? failure.message
              : "Couldn’t update your favourites.",
      });
    }
    setRemoving(null);
  }

  return (
    <div className="grid gap-5">
      <PageHeading title="Favourites" />
      {notice && (
        <p
          role={notice.tone}
          className={
            notice.tone === "alert"
              ? "m-0 max-w-3xl rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red"
              : "m-0 max-w-3xl rounded-control bg-sage/40 px-4 py-3 font-bold"
          }
        >
          {notice.text}
        </p>
      )}
      {state.kind === "loading" && <LoadingState label="Loading your favourites…" />}
      {state.kind === "error" && (
        <ErrorState
          className="max-w-xl"
          title="Couldn’t load your favourites"
          message={state.message}
          onRetry={retry}
        />
      )}
      {state.kind === "ready" && state.items.length === 0 && (
        <EmptyState
          className="max-w-xl"
          title="No favourites yet"
          action={
            <ButtonLink href="/pets" variant="primary">
              Browse pets
            </ButtonLink>
          }
        >
          Save pets you like from their page and they’ll appear here.
        </EmptyState>
      )}
      {state.kind === "ready" && state.items.length > 0 && (
        <AdopterPetList
          pets={state.items}
          action={(pet) => (
            <Button
              size="sm"
              className="justify-self-start"
              aria-label={`Remove ${pet.name} from favourites`}
              disabled={removing !== null}
              onClick={() => void remove(pet)}
            >
              {removing === pet.id ? "Removing…" : "Remove"}
            </Button>
          )}
        />
      )}
    </div>
  );
}
