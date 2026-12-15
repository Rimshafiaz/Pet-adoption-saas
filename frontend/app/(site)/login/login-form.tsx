"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";
import { accountStateFromError, destinationAfterSignIn, type AccountState } from "@/lib/account/guard";
import { api } from "@/lib/api/client";
import { safeNext } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import { createClient } from "@/lib/supabase/client";

async function accountAfterSignIn(): Promise<AccountState> {
  try {
    return { status: "ready", user: await api.me() };
  } catch (error) {
    return accountStateFromError(error);
  }
}

export function LoginForm({ next }: { next: string | null }) {
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const form = new FormData(event.currentTarget);
    setPending(true);
    setError(null);

    const { error } = await createClient().auth.signInWithPassword({
      email: String(form.get("email")),
      password: String(form.get("password")),
    });

    if (error) {
      setError(error.message);
      setPending(false);
      return;
    }
    reloadAt(destinationAfterSignIn(await accountAfterSignIn(), next) ?? safeNext(next));
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="grid gap-6 [&_input]:h-[54px] [&_input]:px-4 [&_input]:text-[17px] [&_label]:text-base"
    >
      <Field label="Email">
        {(control) => <Input {...control} name="email" type="email" required autoComplete="email" />}
      </Field>
      <Field label="Password">
        {(control) => (
          <Input {...control} name="password" type="password" required autoComplete="current-password" />
        )}
      </Field>
      {error && (
        <p role="alert" className="m-0 text-small font-bold text-red">
          {error}
        </p>
      )}
      <Button type="submit" variant="primary" size="lg" disabled={pending} className="mt-2 h-14! justify-self-center px-11! text-lg!">
        {pending ? "Logging in…" : "Log in"}
      </Button>
    </form>
  );
}
