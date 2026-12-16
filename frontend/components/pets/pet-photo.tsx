"use client";

import Image from "next/image";
import { useState } from "react";

import type { Species } from "@/lib/api/types";
import { cx } from "@/lib/cx";
import { SPECIES_PHOTO } from "@/lib/pets/species";

export function PetPhoto({
  src,
  alt,
  name,
  species,
  sizes,
  priority = false,
  natural = false,
  className,
}: {
  src: string | null;
  alt: string;
  name: string;
  species: Species;
  sizes: string;
  priority?: boolean;
  natural?: boolean;
  className?: string;
}) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const showImage = src !== null && failedSrc !== src;
  if (natural && showImage) {
    return (
      <Image
        src={src}
        alt={alt}
        width={864}
        height={648}
        sizes={sizes}
        priority={priority}
        className="block h-auto max-h-[min(28rem,65vh)] w-auto max-w-full rounded-card"
        onError={() => setFailedSrc(src)}
      />
    );
  }
  return (
    <div className={cx("relative overflow-hidden", SPECIES_PHOTO[species], className)}>
      {showImage ? (
        <Image
          src={src}
          alt={alt}
          fill
          sizes={sizes}
          priority={priority}
          className="object-cover object-[50%_25%]"
          onError={() => setFailedSrc(src)}
        />
      ) : (
        <span
          role="img"
          aria-label={`${name}: no photo yet`}
          className="absolute inset-0 grid place-items-center p-4 text-center font-display text-lg leading-tight font-extrabold text-ink/55"
        >
          No photo yet
        </span>
      )}
    </div>
  );
}
