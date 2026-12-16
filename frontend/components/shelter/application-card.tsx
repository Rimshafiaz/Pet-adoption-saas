"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { CompleteAdoption, type CompleteAdoptionResult } from "@/components/shelter/complete-adoption";
import { Button } from "@/components/ui/button";
import { Field, Textarea } from "@/components/ui/field";
import { StatusPill, statusLabel } from "@/components/ui/status-pill";
import { DECISION_LABEL, gardenLabel, housingLabel } from "@/lib/adopter/applications";
import { api } from "@/lib/api/client";
import type { ShelterAdoptionApplicationRead } from "@/lib/api/types";
import { telHref } from "@/lib/account/shelter-profile";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import { formatDate } from "@/lib/pets/format";
import {
  availableDecisions,
  canCompleteAdoption,
  DECISION_COPY,
  decisionBody,
  decisionWarning,
  failureMessage,
  NOTES_LIMIT,
  pendingBlockedNote,
  refreshesView,
  reviewFailure,
  validateNotes,
  type Decision,
} from "@/lib/shelter/applications";

export type ReviewOutcome = { tone: "status" | "alert"; text: string };

const LINK = "underline decoration-2 underline-offset-4 hover:decoration-coral";

export function ApplicationCard({
  application,
  returnTo,
  onChanged,
}: {
  application: ShelterAdoptionApplicationRead;
  returnTo: string;
  onChanged: (outcome: ReviewOutcome) => void;
}) {
  const { pet, applicant } = application;
  const allowed = availableDecisions(application);
  const [open, setOpen] = useState<Decision | null>(null);
  const [notes, setNotes] = useState(application.shelter_notes ?? "");
  const [notesError, setNotesError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const groupRef = useRef<HTMLDivElement>(null);
  const focusNotes = () => groupRef.current?.querySelector("textarea")?.focus();
  const triggers = useRef<Partial<Record<Decision, HTMLButtonElement | null>>>({});
  const lastTrigger = useRef<Decision | null>(null);
  const decision = open && allowed.includes(open) ? open : null;
  const titleId = `review-${application.id}`;
  const decided = DECISION_LABEL[application.status];

  useEffect(() => {
    if (decision) focusNotes();
    else if (lastTrigger.current) {
      triggers.current[lastTrigger.current]?.focus();
      lastTrigger.current = null;
    }
  }, [decision]);

  function close() {
    lastTrigger.current = open;
    setOpen(null);
    setNotesError(null);
  }

  async function decide(chosen: Decision) {
    const problem = validateNotes(notes);
    setNotesError(problem);
    if (problem) return focusNotes();
    setPending(true);
    setError(null);
    const body = decisionBody(notes, application.shelter_notes);
    try {
      await (chosen === "approve"
        ? api.approveApplication(application.id, body)
        : api.rejectApplication(application.id, body));
      setPending(false);
      setOpen(null);
      onChanged({
        tone: "status",
        text:
          chosen === "approve"
            ? `${applicant.display_name}’s application was approved. ${pet.name} is now reserved.`
            : chosen === "revoke"
              ? `The approval for ${applicant.display_name} was revoked. ${pet.name} is available again.`
              : `${applicant.display_name}’s application for ${pet.name} was rejected.`,
      });
      return;
    } catch (caught) {
      const failure = reviewFailure(caught);
      setPending(false);
      if (failure.kind === "signed-out") return reloadAt(loginHref(returnTo));
      if (failure.kind === "onboarding") return reloadAt("/onboarding");
      if (failure.kind === "invalid") {
        setNotesError(failure.message);
        return focusNotes();
      }
      if (refreshesView(failure)) return onChanged({ tone: "alert", text: failureMessage(failure, "") });
      setError(failureMessage(failure, "Couldn’t save your decision."));
    }
  }

  async function adopted(result: CompleteAdoptionResult) {
    if (result.ok) {
      onChanged({
        tone: "status",
        text: `${pet.name} has been adopted by ${applicant.display_name}. Any remaining pending applications were rejected.`,
      });
      return;
    }
    if (result.failure.kind === "signed-out") return reloadAt(loginHref(returnTo));
    if (result.failure.kind === "onboarding") return reloadAt("/onboarding");
    if (refreshesView(result.failure)) return onChanged({ tone: "alert", text: failureMessage(result.failure, "") });
    setError(failureMessage(result.failure, "Couldn’t complete the adoption."));
  }

  const answers: [string, string | null][] = [
    ["Home", housingLabel(application.housing_type)],
    ["City", application.city],
    ["Garden", gardenLabel(application.has_garden)],
    ["Other pets", application.other_pets],
    ["Experience", application.experience],
    ["Message", application.message],
  ];
  const blocked = pendingBlockedNote(application);

  return (
    <article
      aria-labelledby={titleId}
      className="grid gap-3.5 rounded-card bg-paper p-[clamp(1rem,0.75rem+0.75vw,1.5rem)] break-words"
    >
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="grid min-w-0 gap-0.5">
          <h2 id={titleId} className="m-0 font-display text-subsection font-extrabold">
            {applicant.display_name}
            <span className="font-body text-lead font-normal text-ink-2"> for </span>
            <Link
              href={`/shelter/pets/${pet.id}`}
              className={`${LINK} max-nav:inline-block max-nav:py-2.5`}
              aria-label={`${pet.name} (manage pet)`}
            >
              {pet.name}
            </Link>
          </h2>
          <p className="m-0 mt-1 text-meta text-ink-2">
            Applied {formatDate(application.created_at)}
            {decided && application.decided_at && ` · ${decided} ${formatDate(application.decided_at)}`}
            {" · "}Pet {statusLabel(pet.status).toLowerCase()}
          </p>
        </div>
        <StatusPill status={application.status} />
      </div>

      <details className="group">
        <summary className="inline-flex min-h-11 cursor-pointer items-center text-meta font-extrabold underline decoration-2 underline-offset-4">
          Answers and contact
        </summary>
        <div className="mt-2 grid gap-4">
          <p className="m-0 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span className="text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">Contact</span>
            <a href={`mailto:${applicant.email}`} className={`${LINK} font-bold [overflow-wrap:anywhere] max-nav:inline-block max-nav:py-2`}>
              {applicant.email}
            </a>
            {application.contact_phone ? (
              <a href={telHref(application.contact_phone)} className={`${LINK} font-bold max-nav:inline-block max-nav:py-2`}>
                {application.contact_phone}
              </a>
            ) : (
              <span className="text-ink-2">Phone not given</span>
            )}
          </p>
          <dl className="m-0 grid gap-x-6 gap-y-4 sm:grid-cols-2">
            {answers.map(([term, value]) => (
              <div key={term} className="grid min-w-0 gap-0.5">
                <dt className="text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">{term}</dt>
                <dd className="m-0 whitespace-pre-line">{value || "Not given"}</dd>
              </div>
            ))}
          </dl>
          {application.shelter_notes && (
            <div className="grid gap-0.5 rounded-control bg-cream px-4 py-3">
              <p className="m-0 text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">Your notes (private)</p>
              <p className="m-0 whitespace-pre-line">{application.shelter_notes}</p>
            </div>
          )}
        </div>
      </details>

      {blocked && <p className="m-0 text-meta text-ink-2">{blocked}</p>}

      {decision ? (
        <div
          ref={groupRef}
          role="group"
          aria-label={`Confirm: ${DECISION_COPY[decision].action}`}
          className={`grid gap-3 rounded-control p-4 ${decision === "approve" ? "bg-sage/40" : "bg-rose/50"}`}
        >
          <p className="m-0 font-bold">{decisionWarning(decision, application)}</p>
          <Field
            label="Private notes (optional)"
            hint="Only your shelter can see these."
            error={notesError ?? undefined}
          >
            {(control) => (
              <Textarea
                {...control}
                rows={3}
                maxLength={NOTES_LIMIT}
                value={notes}
                disabled={pending}
                onChange={(event) => setNotes(event.target.value)}
              />
            )}
          </Field>
          <div className="flex flex-wrap gap-2">
            <Button
              variant={decision === "approve" ? "dark" : "danger"}
              size="sm"
              disabled={pending}
              onClick={() => void decide(decision)}
            >
              {pending ? DECISION_COPY[decision].pending : DECISION_COPY[decision].confirm}
            </Button>
            <Button size="sm" disabled={pending} onClick={close}>
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        (allowed.length > 0 || canCompleteAdoption(application)) && (
          <div className="flex flex-wrap items-start gap-2">
            {canCompleteAdoption(application) && (
              <CompleteAdoption
                petId={pet.id}
                petName={pet.name}
                onDone={(result) => {
                  setError(null);
                  return adopted(result);
                }}
              />
            )}
            {allowed.map((choice) => (
              <Button
                key={choice}
                ref={(element) => {
                  triggers.current[choice] = element;
                }}
                size="sm"
                variant={choice === "approve" ? "dark" : choice === "reject" ? "secondary" : "quiet"}
                onClick={() => {
                  setError(null);
                  setOpen(choice);
                }}
              >
                {DECISION_COPY[choice].action}
              </Button>
            ))}
          </div>
        )
      )}
      {error && (
        <p role="alert" className="m-0 rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red">
          {error}
        </p>
      )}
    </article>
  );
}
