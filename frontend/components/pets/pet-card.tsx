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
  roomy = false,
}: {
  pet: PetRead;
  href: string;
  now: Date;
  featured?: boolean;
  roomy?: boolean;
}) {
  return (
    <article
      data-featured={featured || undefined}
      className={cx(
        "relative flex h-full min-w-0 flex-col overflow-hidden rounded-card",
        SPECIES_PLATE[pet.species],
        FOCUS_WITHIN,
      )}
    >
      {pet.status !== "adopted" && <FavouriteHeart petId={pet.id} petName={pet.name} />}
      <PetPhoto
        src={pet.primary_photo_url}
        alt={petPhotoAlt(pet)}
        name={pet.name}
        species={pet.species}
        priority={featured}
        sizes={
          featured
            ? "(min-width: 1600px) 45vw, (min-width: 1200px) 33vw, (min-width: 760px) 50vw, 100vw"
            : "(min-width: 1200px) 25vw, (min-width: 760px) 33vw, (min-width: 500px) 50vw, 100vw"
        }
        className={cx(
          "aspect-[16/10]",
          featured && "@min-[76.5rem]:aspect-auto @min-[76.5rem]:min-h-0 @min-[76.5rem]:flex-1",
        )}
      />
      <div
        className={cx(
          "flex flex-1 flex-col gap-2 px-5 pt-4 pb-5",
          featured && "@min-[76.5rem]:flex-none @min-[76.5rem]:px-6 @min-[76.5rem]:pb-6",
        )}
      >
        {featured && (
          <p className="m-0 self-start rounded-full bg-ink px-3 py-1 text-label font-extrabold tracking-[0.09em] text-yellow uppercase">
            Featured pet
          </p>
        )}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2
            className={cx(
              "m-0 min-w-0 font-display leading-none font-extrabold tracking-[-0.03em] break-words",
              featured ? "text-card-feature" : "text-card",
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
        <p className={cx("m-0 font-semibold", roomy ? "text-lead" : "text-meta")}>{cardFacts(pet)}</p>
        {featured && pet.description && <p className="m-0 line-clamp-3 max-w-[52ch] text-lead">{pet.description}</p>}
        <p className={cx("m-0 font-bold text-ink/75", roomy ? "text-meta" : "text-small", !featured && "mt-auto pt-2")}>
          {listedLabel(pet.created_at, now)}
        </p>
      </div>
    </article>
  );
}
