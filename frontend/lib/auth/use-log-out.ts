"use client";

import { useState } from "react";

import { createClient } from "@/lib/supabase/client";

import { SignOutError, reloadAt, signOut } from "./sign-out";

export function useLogOut(destination: string) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function logOut() {
    setPending(true);
    setError(null);
    try {
      await signOut(createClient().auth);
    } catch (failure) {
      setError(failure instanceof SignOutError ? failure.message : new SignOutError([failure]).message);
      setPending(false);
      return;
    }
    reloadAt(destination);
  }

  return { logOut, pending, error, dismiss: () => setError(null) };
}
