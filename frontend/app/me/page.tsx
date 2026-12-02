"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { api } from "@/lib/api/client";
import { ApiError } from "@/lib/api/request";
import type { UserProfile } from "@/lib/api/types";
import { createClient } from "@/lib/supabase/client";

export default function MePage() {
  const router = useRouter();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .me()
      .then(setProfile)
      .catch((err: unknown) => {
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login?next=/me");
          return;
        }
        setError(err instanceof Error ? err.message : "Could not load your profile");
      });
  }, [router]);

  async function logOut() {
    await createClient().auth.signOut();
    router.replace("/login");
    router.refresh();
  }

  return (
    <main className="mx-auto w-full max-w-lg px-4 py-16">
      <h1 className="mb-6 text-2xl font-semibold">My account</h1>
      {error && (
        <p role="alert" className="text-red-600">
          {error}
        </p>
      )}
      {!profile && !error && <p>Loading…</p>}
      {profile && (
        <dl className="grid grid-cols-[8rem_1fr] gap-2">
          <dt className="font-medium">Name</dt>
          <dd>{profile.display_name}</dd>
          <dt className="font-medium">Email</dt>
          <dd>{profile.email}</dd>
          <dt className="font-medium">Role</dt>
          <dd className="capitalize">{profile.role}</dd>
          {profile.shelter && (
            <>
              <dt className="font-medium">City</dt>
              <dd>{profile.shelter.city}</dd>
            </>
          )}
        </dl>
      )}
      <button onClick={logOut} className="mt-8 rounded border px-4 py-2">
        Log out
      </button>
    </main>
  );
}
