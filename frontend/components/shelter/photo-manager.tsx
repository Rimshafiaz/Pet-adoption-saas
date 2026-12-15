"use client";

import Image from "next/image";
import { useEffect, useRef, useState, type ChangeEvent } from "react";

import { Button } from "@/components/ui/button";
import type { PetDetail } from "@/lib/api/types";
import { cx } from "@/lib/cx";
import { SPECIES_PHOTO } from "@/lib/pets/species";
import { MAX_PHOTOS, PHOTO_TYPES, photoErrorMessage, photoFileProblem } from "@/lib/shelter/photos";

type Action = { kind: "upload" } | { kind: "primary" | "delete"; photoId: string };

export const STATUS_VISIBLE_MS = 5000;

export function PhotoManager({
  pet,
  locked,
  onUpload,
  onSetPrimary,
  onDelete,
}: {
  pet: PetDetail;
  locked: boolean;
  onUpload: (file: File) => Promise<void>;
  onSetPrimary: (photoId: string) => Promise<void>;
  onDelete: (photoId: string) => Promise<void>;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [action, setAction] = useState<Action | null>(null);
  const [confirming, setConfirming] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const full = pet.photos.length >= MAX_PHOTOS;
  const busy = action !== null;

  useEffect(() => {
    if (!status) return;
    const timer = setTimeout(() => setStatus(""), STATUS_VISIBLE_MS);
    return () => clearTimeout(timer);
  }, [status]);

  async function run(next: Action, work: () => Promise<void>, done: string) {
    setAction(next);
    setError(null);
    setStatus("");
    try {
      await work();
      setStatus(done);
    } catch (problem) {
      setError(photoErrorMessage(problem));
    }
    setAction(null);
  }

  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const problem = photoFileProblem(file);
    if (problem) {
      setStatus("");
      setError(problem);
      return;
    }
    await run({ kind: "upload" }, () => onUpload(file), "Photo uploaded.");
  }

  const single = pet.photos.length === 1;

  return (
    <section aria-labelledby="photos-title" className="grid gap-4 rounded-card bg-paper p-[clamp(1rem,0.75rem+1vw,1.5rem)]">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h2 id="photos-title" className="m-0 font-display text-section font-extrabold tracking-[-0.02em]">
          Photos
        </h2>
        <p className="m-0 text-meta text-ink-2">
          {pet.photos.length} of {MAX_PHOTOS}
        </p>
      </div>
      {pet.photos.length === 0 ? (
        <p className="m-0 rounded-control bg-cream px-4 py-6 text-center text-ink-2">
          No photos yet. The first photo you add becomes the main photo.
        </p>
      ) : (
        <ul
          role="list"
          className={cx(
            "m-0 grid list-none gap-3 p-0",
            single ? "max-w-[32rem] grid-cols-1" : "grid-cols-[repeat(auto-fill,minmax(min(100%,11rem),1fr))]",
          )}
        >
          {pet.photos.map((photo, index) => {
            const working = action !== null && action.kind !== "upload" && action.photoId === photo.id;
            return (
              <li key={photo.id} className="grid content-start gap-2 rounded-card bg-cream p-2">
                <div
                  className={cx(
                    "relative overflow-hidden rounded-control",
                    single ? "aspect-[4/3]" : "aspect-square",
                    SPECIES_PHOTO[pet.species],
                  )}
                >
                  <Image
                    src={photo.url}
                    alt={`Photo ${index + 1} of ${pet.name}`}
                    fill
                    sizes={single ? "(min-width: 768px) 512px, 100vw" : "(min-width: 768px) 240px, 50vw"}
                    className="object-cover"
                  />
                  {photo.is_primary && (
                    <span className="absolute top-2 left-2 rounded-full bg-ink px-2.5 py-1 text-label font-extrabold text-yellow">
                      Main photo
                    </span>
                  )}
                </div>
                {!locked && (
                  <div className="flex flex-wrap gap-2">
                    {confirming === photo.id ? (
                      <>
                        <Button
                          variant="danger"
                          size="sm"
                          disabled={busy}
                          onClick={() => {
                            setConfirming(null);
                            void run({ kind: "delete", photoId: photo.id }, () => onDelete(photo.id), "Photo deleted.");
                          }}
                        >
                          Delete photo
                        </Button>
                        <Button variant="quiet" size="sm" disabled={busy} onClick={() => setConfirming(null)}>
                          Keep
                        </Button>
                      </>
                    ) : (
                      <>
                        {!photo.is_primary && (
                          <Button
                            size="sm"
                            disabled={busy}
                            aria-label={`Make photo ${index + 1} the main photo`}
                            onClick={() =>
                              void run(
                                { kind: "primary", photoId: photo.id },
                                () => onSetPrimary(photo.id),
                                "Main photo updated.",
                              )
                            }
                          >
                            {working && action?.kind === "primary" ? "Saving…" : "Make main"}
                          </Button>
                        )}
                        <Button
                          variant="quiet"
                          size="sm"
                          disabled={busy}
                          aria-label={`Delete photo ${index + 1}`}
                          onClick={() => setConfirming(photo.id)}
                        >
                          {working && action?.kind === "delete" ? "Deleting…" : "Delete"}
                        </Button>
                      </>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
      {!locked && (
        <div className="flex flex-wrap items-center gap-3">
          <input
            ref={input}
            type="file"
            accept={PHOTO_TYPES.join(",")}
            onChange={handleFile}
            className="sr-only"
            tabIndex={-1}
            aria-hidden="true"
          />
          <Button variant="dark" disabled={busy || full} onClick={() => input.current?.click()}>
            {action?.kind === "upload" ? "Uploading…" : "Add photo"}
          </Button>
          <p className="m-0 text-small text-ink-2">
            {full ? "This pet has the maximum of 10 photos." : "JPEG, PNG or WebP, up to 5 MB."}
          </p>
        </div>
      )}
      {error && (
        <p role="alert" className="m-0 rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red">
          {error}
        </p>
      )}
      <p role="status" className={status ? "m-0 rounded-control bg-sage/40 px-4 py-3 font-bold" : "sr-only"}>
        {status}
      </p>
    </section>
  );
}
