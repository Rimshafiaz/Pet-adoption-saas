"use client";

import { useState, type FormEvent } from "react";

import { FormErrorList, ProfileFields } from "@/components/account/profile-fields";
import { Button } from "@/components/ui/button";
import { PageHeading } from "@/components/ui/states";
import { destinationAfterSignIn } from "@/lib/account/guard";
import {
  buildOnboardingRequest,
  classifyOnboardingError,
  onboardingFormFrom,
  validateOnboardingForm,
} from "@/lib/account/onboarding";
import { api } from "@/lib/api/client";
import { emptyFormErrors, hasFormErrors, type FormErrors } from "@/lib/api/validation";
import { loginHref } from "@/lib/auth/redirect";
import { ONBOARDING_PATH } from "@/lib/auth/routes";
import { reloadAt } from "@/lib/auth/sign-out";
import { useLogOut } from "@/lib/auth/session";

export default function OnboardingPage() {
  const [errors, setErrors] = useState<FormErrors>(emptyFormErrors());
  const [pending, setPending] = useState(false);
  const logOut = useLogOut();
  const loggingOut = logOut.phase === "pending" || logOut.phase === "signed-out";

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const profile = onboardingFormFrom(new FormData(event.currentTarget));
    const nextErrors = validateOnboardingForm(profile);
    setErrors(nextErrors);
    if (hasFormErrors(nextErrors)) return;

    setPending(true);
    try {
      const user = await api.onboard(buildOnboardingRequest(profile));
      reloadAt(destinationAfterSignIn({ status: "ready", user }, null) ?? "/me");
      return;
    } catch (error) {
      const failure = classifyOnboardingError(error);
      if (failure.kind === "already-onboarded") return reloadAt(ONBOARDING_PATH);
      if (failure.kind === "signed-out") return reloadAt(loginHref(ONBOARDING_PATH));
      setErrors(failure.kind === "invalid" ? failure.errors : { fields: {}, form: [failure.message] });
    }
    setPending(false);
  }

  return (
    <div className="mx-auto w-full max-w-xl">
      <PageHeading title="Finish setting up" />
      <p className="mt-0 mb-6 text-ink-2">
        You’re signed in. Tell us how you’ll use Pet Adoption to finish setting up your account. You can’t change the
        account type later.
      </p>
      <form onSubmit={handleSubmit} noValidate className="grid gap-5">
        <ProfileFields errors={errors} disabled={pending} />
        <FormErrorList errors={errors.form} />
        <Button type="submit" variant="primary" disabled={pending} className="justify-self-start">
          {pending ? "Saving…" : "Finish setting up"}
        </Button>
      </form>
      <div className="mt-8 grid justify-items-start gap-2 border-t border-rule pt-6">
        <p className="m-0 text-ink-2">Signed in with the wrong account?</p>
        <Button variant="quiet" size="sm" onClick={() => logOut.logOut("/login")} disabled={loggingOut}>
          {loggingOut ? "Logging out…" : "Log out"}
        </Button>
      </div>
    </div>
  );
}
