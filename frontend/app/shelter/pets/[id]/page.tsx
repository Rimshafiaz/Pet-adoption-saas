"use client";

import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";

import { ArchiveControl } from "@/components/shelter/archive-control";
import { CompleteAdoption } from "@/components/shelter/complete-adoption";
import { HealthRecords, type HealthActions } from "@/components/shelter/health-records";
import { PetForm } from "@/components/shelter/pet-form";
import { PhotoManager } from "@/components/shelter/photo-manager";
import { BackLink } from "@/components/ui/back-link";
import { ButtonLink } from "@/components/ui/button";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { StatusPill } from "@/components/ui/status-pill";
import { api } from "@/lib/api/client";
import { ApiError } from "@/lib/api/request";
import type { PetDetail, PetRead } from "@/lib/api/types";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import { breedOrSpecies } from "@/lib/pets/format";
import { applicationsHref, failureMessage } from "@/lib/shelter/applications";
import { localToday } from "@/lib/shelter/health-form";
import { buildPetUpdate, formValuesFromPet } from "@/lib/shelter/pet-form";
import { classifyRequestError, isEditable, petPageTitle } from "@/lib/shelter/requests";

type State =
  { kind: "loading" } | { kind: "not-found" } | { kind: "error"; message: string } | { kind: "ready"; pet: PetDetail };

const LOCKED: Partial<Record<PetRead["status"], string>> = {
  adopted: "This pet has been adopted, so its details, photos and health records can no longer be changed.",
  archived: "This pet is archived, so its details, photos and health records can no longer be changed.",
};

function ManagePet({ id }: { id: string }) {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [created] = useState(() => searchParams.get("created") === "1");
  const [state, setState] = useState<State>({ kind: "loading" });
  const [adoptionNotice, setAdoptionNotice] = useState<{ tone: "status" | "alert"; text: string } | null>(null);
  const generation = useRef(0);
  const path = `/shelter/pets/${id}`;

  const handleFailure = useCallback(
    (error: unknown) => {
      const failure = classifyRequestError(error);
      if (failure.kind === "signed-out") reloadAt(loginHref(path));
      else if (failure.kind === "onboarding") reloadAt("/onboarding");
      return failure;
    },
    [path],
  );

  const apply = useCallback(
    (current: number, result: { pet: PetDetail } | { error: unknown }) => {
      if (current !== generation.current) return;
      if ("pet" in result) return setState({ kind: "ready", pet: result.pet });
      const failure = handleFailure(result.error);
      if (failure.kind === "not-found") setState({ kind: "not-found" });
      else if (failure.kind === "message") setState({ kind: "error", message: failure.message });
    },
    [handleFailure],
  );

  const load = useCallback(async () => {
    const current = ++generation.current;
    try {
      apply(current, { pet: await api.shelterPet(id) });
    } catch (error) {
      apply(current, { error });
    }
  }, [id, apply]);

  useEffect(() => {
    if (created) router.replace(path, { scroll: false });
  }, [created, router, path]);

  useEffect(() => {
    let active = true;
    const current = ++generation.current;
    api.shelterPet(id).then(
      (pet) => {
        if (active) apply(current, { pet });
      },
      (error: unknown) => {
        if (active) apply(current, { error });
      },
    );
    return () => {
      active = false;
    };
  }, [id, apply]);

  if (state.kind === "loading") return <LoadingState label="Loading pet…" />;
  if (state.kind === "not-found") {
    return (
      <div className="grid justify-items-start gap-4">
        <title>{petPageTitle(null)}</title>
        <h1 className="m-0 font-display text-[clamp(2rem,1.25rem+3vw,2.5rem)] leading-tight font-extrabold">
          We couldn’t find that pet
        </h1>
        <p className="m-0 text-ink-2">It may have been removed, or it belongs to another shelter.</p>
        <ButtonLink href="/shelter/pets" variant="primary">
          Back to your pets
        </ButtonLink>
      </div>
    );
  }
  if (state.kind === "error") {
    return (
      <ErrorState
        title="Couldn’t load this pet"
        message={state.message}
        onRetry={() => {
          setState({ kind: "loading" });
          void load();
        }}
      />
    );
  }

  const pet = state.pet;
  const locked = !isEditable(pet.status);
  const setPet = (next: PetRead) =>
    setState((current) => (current.kind === "ready" ? { kind: "ready", pet: { ...current.pet, ...next } } : current));
  const refresh = async (work: () => Promise<unknown>) => {
    try {
      await work();
    } catch (error) {
      const failure = handleFailure(error);
      await load();
      throw error instanceof Error && failure.kind !== "not-found"
        ? error
        : new Error("This pet is no longer available.");
    }
    await load();
  };
  const mutateHealth = async (work: () => Promise<unknown>) => {
    try {
      await work();
    } catch (error) {
      handleFailure(error);
      if (error instanceof ApiError && (error.status === 404 || error.status === 409)) await load();
      throw error;
    }
    await load();
  };
  const health: HealthActions = {
    addVaccination: (body) => mutateHealth(() => api.addVaccination(pet.id, body)),
    updateVaccination: (recordId, body) => mutateHealth(() => api.updateVaccination(pet.id, recordId, body)),
    deleteVaccination: (recordId) => mutateHealth(() => api.deleteVaccination(pet.id, recordId)),
    addCheckup: (body) => mutateHealth(() => api.addCheckup(pet.id, body)),
    updateCheckup: (recordId, body) => mutateHealth(() => api.updateCheckup(pet.id, recordId, body)),
    deleteCheckup: (recordId) => mutateHealth(() => api.deleteCheckup(pet.id, recordId)),
  };

  return (
    <div className="grid gap-[clamp(1.5rem,1rem+2vw,2.5rem)]">
      <title>{petPageTitle(pet.name)}</title>
      <div>
        <p className="m-0 mb-5">
          <BackLink href="/shelter/pets">Your pets</BackLink>
        </p>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <h1 className="m-0 min-w-0 font-display text-page font-extrabold tracking-[-0.03em] break-words">
            {pet.name}
          </h1>
          <StatusPill status={pet.status} />
        </div>
        <p className="m-0 mt-2 text-lead text-ink-2">
          {breedOrSpecies(pet)}
          {pet.status !== "archived" && (
            <>
              {" · "}
              <Link
                href={`/pets/${pet.id}`}
                className="font-bold underline decoration-2 underline-offset-4 hover:decoration-coral"
              >
                View public page
              </Link>
            </>
          )}
          {" · "}
          <Link
            href={applicationsHref({ pet: pet.id })}
            className="font-bold underline decoration-2 underline-offset-4 hover:decoration-coral"
          >
            Applications
          </Link>
        </p>
        {created && pet.photos.length === 0 && (
          <p role="status" className="m-0 mt-4 rounded-control bg-sage/40 px-4 py-3 font-bold">
            {pet.name} has been added. Add some photos so adopters can meet them.
          </p>
        )}
        {adoptionNotice && (
          <p
            role={adoptionNotice.tone}
            className={
              adoptionNotice.tone === "alert"
                ? "m-0 mt-4 rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red"
                : "m-0 mt-4 rounded-control bg-sage/40 px-4 py-3 font-bold"
            }
          >
            {adoptionNotice.text}
          </p>
        )}
        {LOCKED[pet.status] && (
          <p className="m-0 mt-4 rounded-control bg-sand px-4 py-3 font-semibold">{LOCKED[pet.status]}</p>
        )}
      </div>

      {pet.status === "reserved" && (
        <section
          aria-labelledby="adoption-title"
          className="grid max-w-3xl gap-3 rounded-card bg-yellow-tint p-[clamp(1rem,0.6rem+1.5vw,1.5rem)]"
        >
          <h2 id="adoption-title" className="m-0 font-display text-subsection font-extrabold">
            {pet.name} is reserved
          </h2>
          <p className="m-0 max-w-[60ch] text-ink-2">
            An application has been approved. When the adoption is finalised, complete it here or from the{" "}
            <Link
              href={applicationsHref({ pet: pet.id, status: "approved" })}
              className="font-bold text-ink underline decoration-2 underline-offset-4 hover:decoration-coral"
            >
              approved application
            </Link>
            .
          </p>
          <CompleteAdoption
            petId={pet.id}
            petName={pet.name}
            onDone={async (result) => {
              if (result.ok) {
                setAdoptionNotice({
                  tone: "status",
                  text: `${pet.name} has been adopted. Any remaining pending applications were rejected.`,
                });
              } else if (result.failure.kind === "signed-out") return reloadAt(loginHref(path));
              else if (result.failure.kind === "onboarding") return reloadAt("/onboarding");
              else
                setAdoptionNotice({
                  tone: "alert",
                  text: failureMessage(result.failure, "Couldn’t complete the adoption."),
                });
              await load();
            }}
          />
        </section>
      )}

      <div className="grid items-start gap-[clamp(2.5rem,1.75rem+3vw,4rem)] min-[80rem]:grid-cols-[minmax(0,1fr)_minmax(22rem,30rem)] min-[80rem]:gap-x-[clamp(4rem,1rem+4vw,7rem)]">
        <div className="min-[80rem]:col-start-2 min-[80rem]:row-start-1">
          <PhotoManager
            pet={pet}
            locked={locked}
            onUpload={(file) => refresh(() => api.uploadPhoto(pet.id, file))}
            onSetPrimary={(photoId) => refresh(() => api.setPrimaryPhoto(pet.id, photoId))}
            onDelete={(photoId) => refresh(() => api.deletePhoto(pet.id, photoId))}
          />
        </div>

        <div className="grid min-w-0 gap-[clamp(2rem,1.5rem+2vw,3rem)] min-[80rem]:col-start-1 min-[80rem]:row-start-1">
          <section aria-labelledby="details-title" className="grid gap-4">
            <h2 id="details-title" className="m-0 font-display text-section font-extrabold tracking-[-0.02em]">
              Details
            </h2>
            <PetForm
              initial={formValuesFromPet(pet)}
              submitLabel="Save changes"
              pendingLabel="Saving…"
              disabled={locked}
              onSignedOut={() => reloadAt(loginHref(path))}
              onSubmit={async (values) => {
                const changes = buildPetUpdate(values, pet);
                if (Object.keys(changes).length === 0) return { message: "No changes to save." };
                try {
                  setPet(await api.updatePet(pet.id, changes));
                } catch (error) {
                  void load();
                  throw error;
                }
                return { message: "Changes saved." };
              }}
            />
          </section>

          <HealthRecords pet={pet} locked={locked} today={localToday(new Date())} actions={health} />

          {pet.status === "available" && (
            <ArchiveControl
              name={pet.name}
              onArchive={async () => {
                try {
                  setPet(await api.archivePet(pet.id));
                  return null;
                } catch (error) {
                  const failure = handleFailure(error);
                  void load();
                  return failure.kind === "message" ? failure.message : "This pet can no longer be archived.";
                }
              }}
            />
          )}
        </div>
      </div>
    </div>
  );
}

function ManagePetRoute() {
  const { id } = useParams<{ id: string }>();
  return <ManagePet key={id} id={id} />;
}

export default function ManagePetPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading pet…" />}>
      <ManagePetRoute />
    </Suspense>
  );
}
