"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { ApplicationFields } from "@/components/adopter/application-fields";
import { FormErrorList } from "@/components/account/profile-fields";
import { BackLink } from "@/components/ui/back-link";
import { Button, ButtonLink } from "@/components/ui/button";
import { ErrorState, LoadingState, PageHeading } from "@/components/ui/states";
import {
  adopterFailure,
  applicationValuesFrom,
  buildApplication,
  openApplicationFor,
  validateApplication,
} from "@/lib/adopter/applications";
import { api } from "@/lib/api/client";
import type { AdoptionApplicationRead, PetDetail } from "@/lib/api/types";
import { emptyFormErrors, hasFormErrors, type FormErrors } from "@/lib/api/validation";
import { loginHref } from "@/lib/auth/redirect";
import { applyHref } from "@/lib/auth/routes";
import { reloadAt } from "@/lib/auth/sign-out";
import { breedOrSpecies, formatDate } from "@/lib/pets/format";

type State =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "not-found" }
  | { kind: "ready"; pet: PetDetail; existing: AdoptionApplicationRead | null };

export default function ApplyPage() {
  const { id } = useParams<{ id: string }>();
  const [state, setState] = useState<State>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    Promise.all([api.pet(id), api.myApplications()]).then(
      ([pet, applications]) => {
        if (active) setState({ kind: "ready", pet, existing: openApplicationFor(applications, pet.id) });
      },
      (error: unknown) => {
        if (!active) return;
        const failure = adopterFailure(error);
        if (failure.kind === "signed-out") return reloadAt(loginHref(applyHref(id)));
        if (failure.kind === "onboarding") return reloadAt("/onboarding");
        if (failure.kind === "not-found") return setState({ kind: "not-found" });
        setState({ kind: "error", message: failure.kind === "message" ? failure.message : "Something went wrong." });
      },
    );
    return () => {
      active = false;
    };
  }, [id, attempt]);

  if (state.kind === "loading") return <LoadingState label="Loading…" className="max-w-xl" />;
  if (state.kind === "error") {
    return (
      <ErrorState
        className="max-w-xl"
        title="Couldn’t load this pet"
        message={state.message}
        onRetry={() => {
          setState({ kind: "loading" });
          setAttempt((count) => count + 1);
        }}
      />
    );
  }
  if (state.kind === "not-found") {
    return (
      <Notice
        title="We couldn’t find that pet"
        action={
          <ButtonLink href="/pets" variant="primary">
            Browse pets
          </ButtonLink>
        }
      >
        It may have been adopted or removed.
      </Notice>
    );
  }
  const { pet, existing } = state;
  if (existing) {
    return (
      <Notice
        title={`You’ve already applied for ${pet.name}`}
        action={
          <ButtonLink href="/me/applications" variant="primary">
            View your applications
          </ButtonLink>
        }
      >
        You applied on {formatDate(existing.created_at)}. The shelter will be in touch.
      </Notice>
    );
  }
  if (pet.status !== "available") {
    return (
      <Notice
        title={`${pet.name} isn’t accepting applications`}
        action={
          <ButtonLink href={`/pets/${pet.id}`} variant="primary">
            Back to this pet
          </ButtonLink>
        }
      >
        Another adoption may be in progress. Browse other pets who are looking for a home.
      </Notice>
    );
  }
  return <ApplicationForm pet={pet} />;
}

function Notice({ title, children, action }: { title: string; children: string | string[]; action: React.ReactNode }) {
  return (
    <div className="grid max-w-xl justify-items-start gap-4 [overflow-wrap:anywhere]">
      <h1 className="m-0 font-display text-[clamp(2rem,1.25rem+3vw,2.5rem)] leading-tight font-extrabold">{title}</h1>
      <p className="m-0 text-ink-2">{children}</p>
      {action}
    </div>
  );
}

function ApplicationForm({ pet }: { pet: PetDetail }) {
  const router = useRouter();
  const [errors, setErrors] = useState<FormErrors>(emptyFormErrors());
  const [pending, setPending] = useState(false);
  const [conflict, setConflict] = useState<string | null>(null);

  useEffect(() => {
    if (pending || !hasFormErrors(errors)) return;
    const invalid = document.querySelector<HTMLElement>("#application-form [aria-invalid=true]");
    (invalid?.tagName === "FIELDSET" ? invalid.querySelector<HTMLElement>("input") : invalid)?.focus();
  }, [errors, pending]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const values = applicationValuesFrom(new FormData(event.currentTarget));
    const problems = validateApplication(values);
    setConflict(null);
    if (hasFormErrors(problems)) return setErrors(problems);
    setErrors(emptyFormErrors());
    setPending(true);
    try {
      const application = await api.apply(pet.id, buildApplication(values));
      router.push(`/me/applications?submitted=${encodeURIComponent(application.id)}`);
      return;
    } catch (error) {
      const failure = adopterFailure(error);
      if (failure.kind === "signed-out") return reloadAt(loginHref(applyHref(pet.id)));
      if (failure.kind === "onboarding") return reloadAt("/onboarding");
      if (failure.kind === "invalid") setErrors(failure.errors);
      else if (failure.kind === "conflict") setConflict(failure.message);
      else if (failure.kind === "not-found") setConflict(`${pet.name} is no longer listed.`);
      else setErrors({ fields: {}, form: [failure.message] });
    }
    setPending(false);
  }

  return (
    <div className="grid gap-8 break-words">
      <div>
        <p className="m-0 mb-5">
          <BackLink href={`/pets/${pet.id}`}>Back to {pet.name}</BackLink>
        </p>
        <PageHeading title={`Apply to adopt ${pet.name}`} />
        <p className="m-0 -mt-2 max-w-[60ch] text-lead text-ink-2">
          {breedOrSpecies(pet)}. Your answers go to the shelter, who will review your application and get in touch.
        </p>
      </div>
      {conflict && (
        <div role="alert" className="grid gap-2 rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red">
          <p className="m-0">{conflict}</p>
          <p className="m-0">
            <Link href="/me/applications" className="underline decoration-2 underline-offset-4">
              View your applications
            </Link>
          </p>
        </div>
      )}
      <form
        id="application-form"
        onSubmit={submit}
        noValidate
        className="grid gap-[clamp(1.75rem,1.5rem+1vw,2.5rem)] rounded-card border-t-4 border-yellow bg-sand p-[clamp(1.25rem,0.5rem+3vw,3rem)]"
      >
        <ApplicationFields errors={errors} disabled={pending} />
        <FormErrorList errors={errors.form} />
        <div className="border-t border-ink/15 pt-[clamp(1.5rem,1.25rem+1vw,2rem)]">
          <Button type="submit" variant="primary" size="lg" disabled={pending}>
            {pending ? "Sending…" : "Send application"}
          </Button>
        </div>
      </form>
    </div>
  );
}
