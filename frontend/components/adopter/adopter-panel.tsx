"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Button, ButtonLink } from "@/components/ui/button";
import { StatusPill } from "@/components/ui/status-pill";
import { openApplicationFor, adopterFailure } from "@/lib/adopter/applications";
import { useAccount } from "@/lib/account/account-context";
import { api } from "@/lib/api/client";
import type { AdoptionApplicationRead, PetStatus } from "@/lib/api/types";
import { loginHref } from "@/lib/auth/redirect";
import { applyHref } from "@/lib/auth/routes";
import { formatDate } from "@/lib/pets/format";

type Data =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; application: AdoptionApplicationRead | null; favourite: boolean };

const PANEL = "grid gap-3 rounded-card bg-yellow-tint p-4 [overflow-wrap:anywhere]";
const LINK = "font-bold underline decoration-2 underline-offset-4 hover:decoration-coral";

export function AdopterPanel({ petId, petName, petStatus }: { petId: string; petName: string; petStatus: PetStatus }) {
  const { state, retry } = useAccount();
  const adopterId = state.status === "ready" && state.user.role === "adopter" ? state.user.id : null;

  if (state.status === "loading") {
    return (
      <div className={PANEL} aria-busy="true">
        <p className="m-0 text-ink-2">Checking your account…</p>
      </div>
    );
  }
  if (state.status === "signed-out") {
    return (
      <div className={PANEL}>
        <p className="m-0 font-bold">Interested in {petName}?</p>
        <div className="flex flex-wrap items-center gap-3">
          <ButtonLink href={loginHref(applyHref(petId))} variant="primary">
            Log in to apply
          </ButtonLink>
          <Link href="/signup" className={`${LINK} inline-flex min-h-11 items-center`}>
            Create an account
          </Link>
        </div>
      </div>
    );
  }
  if (state.status === "needs-onboarding") {
    return (
      <div className={PANEL}>
        <p className="m-0">
          <Link href="/onboarding" className={LINK}>
            Finish setting up your account
          </Link>{" "}
          to apply or save pets.
        </p>
      </div>
    );
  }
  if (state.status === "error") {
    return (
      <div className={PANEL}>
        <p className="m-0 text-ink-2">We couldn’t check your account.</p>
        <Button size="sm" className="justify-self-start" onClick={retry}>
          Try again
        </Button>
      </div>
    );
  }
  if (!adopterId) {
    return (
      <p className="m-0 rounded-card bg-sand p-4 text-small text-ink-2">
        You’re signed in as a shelter. Only adopter accounts can apply or save pets.
      </p>
    );
  }
  return <AdopterActions key={adopterId} petId={petId} petName={petName} petStatus={petStatus} />;
}

function AdopterActions({ petId, petName, petStatus }: { petId: string; petName: string; petStatus: PetStatus }) {
  const [data, setData] = useState<Data>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api.myApplications(), api.myFavourites()]).then(
      ([applications, favourites]) => {
        if (!active) return;
        setData({
          kind: "ready",
          application: openApplicationFor(applications, petId),
          favourite: favourites.some((pet) => pet.id === petId),
        });
      },
      (error: unknown) => {
        if (!active) return;
        const failure = adopterFailure(error);
        setData({ kind: "error", message: failure.kind === "message" ? failure.message : "Something went wrong." });
      },
    );
    return () => {
      active = false;
    };
  }, [petId, attempt]);

  if (data.kind === "loading") {
    return (
      <div className={PANEL} aria-busy="true">
        <p className="m-0 text-ink-2">Loading…</p>
      </div>
    );
  }
  if (data.kind === "error") {
    return (
      <div className={PANEL}>
        <p role="alert" className="m-0 text-ink-2">
          {data.message}
        </p>
        <Button
          size="sm"
          className="justify-self-start"
          onClick={() => {
            setData({ kind: "loading" });
            setAttempt((count) => count + 1);
          }}
        >
          Try again
        </Button>
      </div>
    );
  }

  const { application, favourite } = data;

  async function toggleFavourite() {
    if (saving) return;
    setSaving(true);
    setProblem(null);
    try {
      await (favourite ? api.removeFavourite(petId) : api.addFavourite(petId));
      setData({ kind: "ready", application, favourite: !favourite });
    } catch (error) {
      const failure = adopterFailure(error);
      setProblem(
        failure.kind === "not-found"
          ? `${petName} is no longer listed.`
          : failure.kind === "message" || failure.kind === "conflict"
            ? failure.message
            : "Couldn’t update your favourites.",
      );
    }
    setSaving(false);
  }

  return (
    <div className={PANEL}>
      <div className="flex flex-wrap items-center gap-3">
        {application ? (
          <p className="m-0 flex flex-wrap items-center gap-2">
            <span>You applied on {formatDate(application.created_at)}</span>
            <StatusPill status={application.status} />
          </p>
        ) : petStatus === "available" ? (
          <ButtonLink href={applyHref(petId)} variant="primary">
            Apply to adopt
          </ButtonLink>
        ) : (
          <p className="m-0 font-bold">{petName} isn’t accepting applications right now.</p>
        )}
        {(petStatus !== "adopted" || favourite) && (
          <Button
            variant={favourite ? "dark" : "secondary"}
            aria-pressed={favourite}
            aria-label={`Save ${petName}`}
            aria-disabled={saving || undefined}
            onClick={() => void toggleFavourite()}
          >
            <span aria-hidden="true">{favourite ? "♥" : "♡"}</span> Save
          </Button>
        )}
      </div>
      {application && (
        <p className="m-0 text-small">
          <Link href="/me/applications" className={LINK}>
            View your applications
          </Link>
        </p>
      )}
      {problem && (
        <p role="alert" className="m-0 text-small font-bold text-red">
          {problem}
        </p>
      )}
    </div>
  );
}
