"use client";

import Image from "next/image";
import { useState } from "react";

import type { PhotoRead, Species } from "@/lib/api/types";
import { cx } from "@/lib/cx";
import { SPECIES_PHOTO } from "@/lib/pets/species";

import { PetPhoto } from "./pet-photo";

export function PetGallery({
  photos,
  name,
  alt,
  species,
}: {
  photos: PhotoRead[];
  name: string;
  alt: string;
  species: Species;
}) {
  const [selectedId, setSelectedId] = useState(photos[0]?.id ?? null);
  const index = Math.max(
    0,
    photos.findIndex((photo) => photo.id === selectedId),
  );
  const selected = photos[index] ?? null;
  return (
    <div className="grid gap-3">
      <PetPhoto
        key={selected?.id ?? "none"}
        src={selected?.url ?? null}
        alt={photos.length > 1 ? `${alt} (photo ${index + 1} of ${photos.length})` : alt}
        name={name}
        species={species}
        priority
        sizes="(min-width: 1200px) 560px, (min-width: 900px) 48vw, 100vw"
        className="aspect-[4/3.4] rounded-card"
      />
      {photos.length > 1 && (
        <ul role="list" aria-label={`Photos of ${name}`} className="m-0 flex list-none flex-wrap gap-2 p-0">
          {photos.map((photo, i) => (
            <li key={photo.id}>
              <a
                href={photo.url}
                aria-label={`Show photo ${i + 1} of ${photos.length}`}
                aria-current={photo.id === selected?.id ? "true" : undefined}
                onClick={(event) => {
                  event.preventDefault();
                  setSelectedId(photo.id);
                }}
                className={cx(
                  "relative block size-16 overflow-hidden rounded-control",
                  SPECIES_PHOTO[species],
                  photo.id === selected?.id ? "outline-3 outline-offset-2 outline-ink" : "opacity-80 hover:opacity-100",
                )}
              >
                <Image src={photo.url} alt="" fill sizes="64px" className="object-cover" />
              </a>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
