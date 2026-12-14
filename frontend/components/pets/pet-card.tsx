import Link from "next/link";

import { FavouriteHeart } from "@/components/adopter/favourite-heart";
import { StatusPill } from "@/components/ui/status-pill";
import type { PetRead } from "@/lib/api/types";
import { cx } from "@/lib/cx";
import { cardFacts, listedLabel, speciesLabel } from "@/lib/pets/format";
import { SPECIES_PLATE } from "@/lib/pets/species";

import { PetPhoto } from "./pet-photo";

const FOCUS_WITHIN =
  "[&:has(a:focus-visible)]:outline-3 [&:has(a:focus-visible)]:outline-offset-3 [&:has(a:focus-visible)]:outline-sky-ink";

export function petPhotoAlt(pet: Pick<PetRead, "name" | "breed" | "species">): string {
  return `${pet.name}, ${(pet.breed?.trim() || speciesLabel(pet.species)).toLowerCase()}`;
}

export function PetCard({
  pet,
  href,
  now,
  featured = false,
}: {
  pet: PetRead;
  href: string;
  now: Date;
  featured?: boolean;
}) {
  return (
    <article
      data-featured={featured || undefined}
      className={cx(
        "relative flex h-full min-w-0 flex-col overflow-hidden rounded-card",
        SPECIES_PLATE[pet.species],
        FOCUS_WITHIN,
        featured && "@min-[31.25rem]:flex-row @min-[47.5rem]:flex-col",
      )}
    >
      <FavouriteHeart petId={pet.id} petName={pet.name} />
      <PetPhoto
        src={pet.primary_photo_url}
        alt={petPhotoAlt(pet)}
        name={pet.name}
        species={pet.species}
        priority={featured}
        sizes={
          featured
            ? "(min-width: 1200px) 580px, (min-width: 760px) 60vw, 100vw"
            : "(min-width: 1200px) 280px, (min-width: 760px) 33vw, (min-width: 500px) 50vw, 100vw"
        }
        className={cx(
          "aspect-square",
          featured &&
            "@min-[31.25rem]:aspect-auto @min-[31.25rem]:min-h-64 @min-[31.25rem]:flex-[1.2] @min-[47.5rem]:min-h-80 @min-[47.5rem]:flex-1",
        )}
      />
      <div
        className={cx(
          "flex flex-1 flex-col gap-1.5 px-4 pt-3 pb-4",
          featured &&
            "gap-2 @min-[31.25rem]:flex-1 @min-[31.25rem]:justify-end @min-[47.5rem]:flex-none @min-[47.5rem]:px-5 @min-[47.5rem]:pb-5",
        )}
      >
        {featured && <p className="m-0 text-xs font-extrabold tracking-[0.09em] uppercase">Featured pet</p>}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2
            className={cx(
              "m-0 min-w-0 font-display leading-none font-extrabold tracking-[-0.03em] [overflow-wrap:anywhere]",
              featured ? "text-[clamp(2rem,1.4rem+2vw,3rem)]" : "text-[1.75rem]",
            )}
          >
            <Link
              href={href}
              className="no-underline after:absolute after:inset-0 after:content-[''] focus-visible:outline-none"
            >
              {pet.name}
            </Link>
          </h2>
          <StatusPill status={pet.status} onPlate />
        </div>
        <p className="m-0 text-sm font-semibold">{cardFacts(pet)}</p>
        {featured && pet.description && <p className="m-0 line-clamp-3 max-w-[46ch] text-base">{pet.description}</p>}
        <p className={cx("m-0 text-[13px] font-bold text-ink/75", !featured && "mt-auto pt-2")}>
          {listedLabel(pet.created_at, now)}
        </p>
      </div>
    </article>
  );
}
