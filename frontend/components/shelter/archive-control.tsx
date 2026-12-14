"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";

export function ArchiveControl({ name, onArchive }: { name: string; onArchive: () => Promise<string | null> }) {
  const [confirming, setConfirming] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function archive() {
    setPending(true);
    setError(null);
    const problem = await onArchive();
    if (problem) {
      setError(problem);
      setConfirming(false);
    }
    setPending(false);
  }

  return (
    <section
      aria-labelledby="archive-title"
      className="grid gap-3 rounded-card bg-cream p-[clamp(1rem,0.6rem+1.5vw,1.5rem)]"
    >
      <h2 id="archive-title" className="m-0 font-display text-xl leading-tight font-extrabold">
        Archive {name}
      </h2>
      <p className="m-0 max-w-[60ch] text-ink-2">
        Archived pets disappear from browsing and can’t receive applications. Any pending applications are rejected.
        This can’t be undone.
      </p>
      {confirming ? (
        <div role="group" aria-label="Confirm archiving" className="flex flex-wrap items-center gap-3">
          <Button variant="danger" disabled={pending} onClick={() => void archive()}>
            {pending ? "Archiving…" : "Yes, archive"}
          </Button>
          <Button variant="quiet" disabled={pending} onClick={() => setConfirming(false)}>
            Cancel
          </Button>
        </div>
      ) : (
        <Button variant="danger" className="justify-self-start" onClick={() => setConfirming(true)}>
          Archive pet
        </Button>
      )}
      {error && (
        <p role="alert" className="m-0 rounded-control bg-red-tint px-4 py-3 text-sm font-bold text-red">
          {error}
        </p>
      )}
    </section>
  );
}
