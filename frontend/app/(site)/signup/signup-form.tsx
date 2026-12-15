"use client";

import { useState, type FormEvent } from "react";

import { FormErrorList, ProfileFields } from "@/components/account/profile-fields";
import { Button, ButtonLink } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";
import { EmptyState } from "@/components/ui/states";
import {
  buildOnboardingRequest,
  classifyOnboardingError,
  onboardingFormFrom,
  validateOnboardingForm,
} from "@/lib/account/onboarding";
import { api } from "@/lib/api/client";
import { emptyFormErrors, hasFormErrors, type FormErrors } from "@/lib/api/validation";
import { loginHref } from "@/lib/auth/redirect";
import { homeAfterRegistration, ONBOARDING_PATH } from "@/lib/auth/routes";
import { reloadAt } from "@/lib/auth/sign-out";
import { PASSWORD_MIN_LENGTH, classifySignUp, classifySignUpError, validateAccount, type SignUpOutcome } from "@/lib/auth/sign-up";
import { createClient } from "@/lib/supabase/client";

type AccountErrors = Partial<Record<"email" | "password", string>>;

async function signUp(email: string, password: string): Promise<SignUpOutcome> {
  try {
    return classifySignUp(await createClient().auth.signUp({ email, password }));
  } catch (error) {
    return classifySignUpError(error);
  }
}

export function SignUpForm() {
  const [accountCreated, setAccountCreated] = useState(false);
  const [checkEmail, setCheckEmail] = useState<string | null>(null);
  const [accountErrors, setAccountErrors] = useState<AccountErrors>({});
  const [errors, setErrors] = useState<FormErrors>(emptyFormErrors());
  const [pending, setPending] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const data = new FormData(event.currentTarget);
    const email = String(data.get("email") ?? "").trim();
    const password = String(data.get("password") ?? "");
    const profile = onboardingFormFrom(data);

    const nextAccountErrors = accountCreated ? {} : validateAccount(email, password);
    const nextErrors = validateOnboardingForm(profile);
    setAccountErrors(nextAccountErrors);
    setErrors(nextErrors);
    if (Object.keys(nextAccountErrors).length > 0 || hasFormErrors(nextErrors)) return;

    setPending(true);
    if (!accountCreated) {
      const outcome = await signUp(email, password);
      if (outcome.kind === "error") {
        if (outcome.field) setAccountErrors({ [outcome.field]: outcome.message });
        else setErrors({ fields: {}, form: [outcome.message] });
        setPending(false);
        return;
      }
      if (outcome.kind === "check-email") {
        setCheckEmail(email);
        return;
      }
      setAccountCreated(true);
    }

    try {
      const user = await api.onboard(buildOnboardingRequest(profile));
      reloadAt(homeAfterRegistration(user.role));
      return;
    } catch (error) {
      const failure = classifyOnboardingError(error);
      if (failure.kind === "already-onboarded") return reloadAt(ONBOARDING_PATH);
      if (failure.kind === "signed-out") return reloadAt(loginHref(ONBOARDING_PATH));
      setErrors(failure.kind === "invalid" ? failure.errors : { fields: {}, form: [failure.message] });
    }
    setPending(false);
  }

  if (checkEmail) {
    return (
      <EmptyState
        title="Check your email"
        action={
          <ButtonLink href="/login" variant="dark">
            Go to log in
          </ButtonLink>
        }
      >
        <p className="m-0">
          If <strong className="text-ink">{checkEmail}</strong> can be used for a new account, we’ve sent it a link to
          confirm your address.
        </p>
        <p className="mt-2 mb-0">
          After confirming, log in. We’ll then ask for your account type and profile again: we don’t keep the details
          you entered here until your email is confirmed.
        </p>
      </EmptyState>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      className="grid gap-6 [&_input:not([type=radio])]:h-[54px] [&_input:not([type=radio])]:px-4 [&_input:not([type=radio])]:text-[17px] [&_label]:text-base [&_legend]:text-base [&_textarea]:px-4 [&_textarea]:text-[17px]"
    >
      {accountCreated ? (
        <p role="status" className="m-0 rounded-control bg-sage/40 px-4 py-3 font-semibold">
          Your account has been created and you’re signed in. We couldn’t save your profile yet: check the details below
          and try again.
        </p>
      ) : (
        <>
          <Field label="Email" error={accountErrors.email}>
            {(control) => <Input {...control} name="email" type="email" required autoComplete="email" />}
          </Field>
          <Field
            label="Password"
            hint={`At least ${PASSWORD_MIN_LENGTH} characters.`}
            error={accountErrors.password}
          >
            {(control) => (
              <Input
                {...control}
                name="password"
                type="password"
                required
                minLength={PASSWORD_MIN_LENGTH}
                autoComplete="new-password"
              />
            )}
          </Field>
        </>
      )}
      <ProfileFields errors={errors} disabled={pending} />
      <FormErrorList errors={errors.form} />
      <Button type="submit" variant="primary" size="lg" disabled={pending} className="mt-2 h-14! justify-self-center px-11! text-lg!">
        {pending ? "Creating your account…" : accountCreated ? "Finish setting up" : "Create account"}
      </Button>
    </form>
  );
}
