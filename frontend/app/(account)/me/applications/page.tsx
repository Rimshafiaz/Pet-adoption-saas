"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { useAdopterList } from "@/components/adopter/use-adopter-list";
import { Button, ButtonLink } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingState, PageHeading } from "@/components/ui/states";
import { StatusPill } from "@/components/ui/status-pill";
import {
  adopterFailure,
  canWithdraw,
  DECISION_LABEL,
  gardenLabel,
  housingLabel,
  statusNote,
  withdrawWarning,
} from "@/lib/adopter/applications";
import { api } from "@/lib/api/client";
import type { AdoptionApplicationRead } from "@/lib/api/types";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import { formatDate, speciesLabel } from "@/lib/pets/format";

type Notice = { tone: "status" | "alert"; text: string } | null;

const load = () => api.myApplications();
const PATH = "/me/applications";

export default function MyApplicationsPage() {
  const submitted = useSearchParams().get("submitted");
  const { state, reload, retry } = useAdopterList(load, PATH);
  const [notice, setNotice] = useState<Notice>(null);

  return (
    <div className="grid gap-5">
      <PageHeading title="My applications" />
      {notice ? (
        <Message notice={notice} />
      ) : (
        submitted &&
        state.kind === "ready" &&
        state.items.some((item) => item.id === submitted) && (
          <Message notice={{ tone: "status", text: "Application sent. The shelter will review it and be in touch." }} />
        )
      )}
      {state.kind === "loading" && <LoadingState label="Loading your applications…" />}
      {state.kind === "error" && (
        <ErrorState title="Couldn’t load your applications" message={state.message} onRetry={retry} />
      )}
      {state.kind === "ready" && state.items.length === 0 && (
        <EmptyState
          title="No applications yet"
          action={
            <ButtonLink href="/pets" variant="primary">
              Browse pets
            </ButtonLink>
          }
        >
          When you apply to adopt a pet, you can follow its progress here.
        </EmptyState>
      )}
      {state.kind === "ready" && state.items.length > 0 && (
        <ul role="list" className="m-0 grid list-none gap-5 p-0">
          {state.items.map((application) => (
            <li key={application.id}>
              <ApplicationCard
                application={application}
                onChanged={(next) => {
                  setNotice(next);
                  reload();
                }}
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Message({ notice }: { notice: NonNullable<Notice> }) {
  return (
    <p
      role={notice.tone}
      className={
        notice.tone === "alert"
          ? "m-0 rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red"
          : "m-0 rounded-control bg-sage/40 px-4 py-3 font-bold"
      }
    >
      {notice.text}
    </p>
  );
}

function ApplicationCard({
  application,
  onChanged,
}: {
  application: AdoptionApplicationRead;
  onChanged: (notice: Notice) => void;
}) {
  const [confirming, setConfirming] = useState(false);
  const [pending, setPending] = useState(false);
  const keepRef = useRef<HTMLButtonElement>(null);
  const withdrawRef = useRef<HTMLButtonElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const returnFocus = useRef(false);

  useEffect(() => {
    if (confirming) keepRef.current?.focus();
    else if (returnFocus.current) {
      returnFocus.current = false;
      (withdrawRef.current ?? headingRef.current)?.focus();
    }
  }, [confirming]);
  const { pet } = application;
  const decided = DECISION_LABEL[application.status];
  const titleId = `application-${application.id}`;

  async function withdraw() {
    setPending(true);
    try {
      await api.withdrawApplication(application.id);
      onChanged({ tone: "status", text: `Your application for ${pet.name} was withdrawn.` });
    } catch (error) {
      const failure = adopterFailure(error);
      if (failure.kind === "signed-out") return reloadAt(loginHref(PATH));
      if (failure.kind === "onboarding") return reloadAt("/onboarding");
      onChanged({
        tone: "alert",
        text:
          failure.kind === "conflict"
            ? "This application can no longer be withdrawn. The list has been refreshed."
            : failure.kind === "not-found"
              ? "That application no longer exists. The list has been refreshed."
              : failure.kind === "message"
                ? failure.message
                : "Couldn’t withdraw your application.",
      });
    }
    setPending(false);
    returnFocus.current = true;
    setConfirming(false);
  }

  return (
    <article aria-labelledby={titleId} className="grid gap-4 rounded-card bg-paper p-[clamp(1rem,0.75rem+1vw,1.5rem)] [overflow-wrap:anywhere]">
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="grid min-w-0 gap-1">
          <h2
            ref={headingRef}
            tabIndex={-1}
            id={titleId}
            className="m-0 font-display text-subsection font-extrabold break-words"
          >
            {pet.status === "archived" ? (
              pet.name
            ) : (
              <Link
                href={`/pets/${pet.id}`}
                className="underline decoration-2 underline-offset-4 hover:decoration-coral max-nav:inline-block max-nav:py-2"
              >
                {pet.name}
              </Link>
            )}
          </h2>
          <p className="m-0 text-small text-ink-2">
            {speciesLabel(pet.species)} · Applied {formatDate(application.created_at)}
            {decided && application.decided_at && ` · ${decided} ${formatDate(application.decided_at)}`}
          </p>
        </div>
        <StatusPill status={application.status} />
      </div>
      <p className="m-0 text-lead">{statusNote(application)}</p>
      <details className="group">
        <summary className="inline-flex min-h-11 cursor-pointer items-center text-meta font-bold underline decoration-2 underline-offset-4">
          Your answers
        </summary>
        <dl className="m-0 mt-2 grid gap-3">
          {(
            [
              ["Home", housingLabel(application.housing_type)],
              ["Garden", gardenLabel(application.has_garden)],
              ["City", application.city],
              ["Contact phone", application.contact_phone],
              ["Other pets", application.other_pets],
              ["Experience", application.experience],
              ["Message", application.message],
            ] as const
          ).map(([term, value]) => (
            <div key={term} className="grid gap-0.5">
              <dt className="text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">{term}</dt>
              <dd className="m-0 whitespace-pre-line [overflow-wrap:anywhere]">{value || "Not given"}</dd>
            </div>
          ))}
        </dl>
      </details>
      {canWithdraw(application) &&
        (confirming ? (
          <div role="group" aria-label="Confirm withdrawal" className="grid gap-3 rounded-control bg-rose/50 p-4">
            <p className="m-0 font-bold">{withdrawWarning(application)}</p>
            <div className="flex flex-wrap gap-2">
              <Button variant="danger" size="sm" disabled={pending} onClick={() => void withdraw()}>
                {pending ? "Withdrawing…" : "Yes, withdraw"}
              </Button>
              <Button
                ref={keepRef}
                size="sm"
                disabled={pending}
                onClick={() => {
                  returnFocus.current = true;
                  setConfirming(false);
                }}
              >
                Keep application
              </Button>
            </div>
          </div>
        ) : (
          <div>
            <Button ref={withdrawRef} size="sm" variant="quiet" onClick={() => setConfirming(true)}>
              Withdraw application
            </Button>
          </div>
        ))}
    </article>
  );
}
