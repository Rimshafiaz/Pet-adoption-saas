"use client";

import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import type { PetRead } from "@/lib/api/types";
import { completeAdoptionWarning, reviewFailure, type ReviewFailure } from "@/lib/shelter/applications";

export type CompleteAdoptionResult = { ok: true; pet: PetRead } | { ok: false; failure: ReviewFailure };

export async function completeAdoption(petId: string): Promise<CompleteAdoptionResult> {
  try {
    return { ok: true, pet: await api.markAdopted(petId) };
  } catch (error) {
    return { ok: false, failure: reviewFailure(error) };
  }
}

export function CompleteAdoption({
  petId,
  petName,
  onDone,
  className,
}: {
  petId: string;
  petName: string;
  onDone: (result: CompleteAdoptionResult) => void | Promise<void>;
  className?: string;
}) {
  const [confirming, setConfirming] = useState(false);
  const [pending, setPending] = useState(false);
  const keepRef = useRef<HTMLButtonElement>(null);
  const openRef = useRef<HTMLButtonElement>(null);
  const returnFocus = useRef(false);

  useEffect(() => {
    if (confirming) keepRef.current?.focus();
    else if (returnFocus.current) {
      returnFocus.current = false;
      openRef.current?.focus();
    }
  }, [confirming]);

  async function run() {
    setPending(true);
    const result = await completeAdoption(petId);
    setPending(false);
    returnFocus.current = !result.ok;
    setConfirming(false);
    await onDone(result);
  }

  return (
    <div className={className}>
      {confirming ? (
        <div role="group" aria-label="Confirm adoption" className="grid gap-3 rounded-control bg-sage/40 p-4">
          <p className="m-0 font-bold">{completeAdoptionWarning(petName)}</p>
          <div className="flex flex-wrap gap-2">
            <Button variant="dark" size="sm" disabled={pending} onClick={() => void run()}>
              {pending ? "Completing…" : "Yes, complete adoption"}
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
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        <Button ref={openRef} variant="dark" size="sm" onClick={() => setConfirming(true)}>
          Complete adoption
        </Button>
      )}
    </div>
  );
}
