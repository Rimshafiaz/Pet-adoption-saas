import Link from "next/link";

import { PetPhoto } from "@/components/pets/pet-photo";
import { buttonClasses } from "@/components/ui/button";
import { StatusPill } from "@/components/ui/status-pill";
import type { PetRead } from "@/lib/api/types";
import { breedOrSpecies, formatDate, shortAge, sizeLabel } from "@/lib/pets/format";

const HEAD = "text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase";
const LABEL = "text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase @min-[48rem]:hidden";
const COLUMNS = "@min-[48rem]:grid-cols-[minmax(0,2.4fr)_8rem_minmax(0,1fr)_9rem_7rem]";

export function PetTable({ pets }: { pets: PetRead[] }) {
  return (
    <div className="@container rounded-card bg-paper px-[clamp(1rem,0.75rem+1vw,1.5rem)]">
      <div
        aria-hidden="true"
        className={`hidden gap-5 py-4 @min-[48rem]:grid ${COLUMNS} ${HEAD}`}
      >
        <span>Pet</span>
        <span>Status</span>
        <span>Details</span>
        <span>Listed</span>
        <span className="sr-only">Actions</span>
      </div>
      <ul role="list" className="m-0 list-none divide-y divide-rule p-0 @min-[48rem]:border-t @min-[48rem]:border-rule">
        {pets.map((pet) => (
          <li
            key={pet.id}
            className={`grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-5 gap-y-3 py-4 @min-[48rem]:py-3.5 ${COLUMNS}`}
          >
            <div className="col-span-2 flex min-w-0 items-center gap-4 @min-[48rem]:col-span-1">
              <PetPhoto
                src={pet.primary_photo_url}
                alt=""
                name={pet.name}
                species={pet.species}
                sizes="72px"
                className="size-[clamp(3.5rem,3rem+1.2vw,4.5rem)] shrink-0 rounded-control [&_span]:hidden"
              />
              <div className="min-w-0">
                <p className="m-0 font-display text-item font-extrabold break-words">
                  {pet.name}
                </p>
                <p className="m-0 mt-0.5 truncate text-meta text-ink-2">{breedOrSpecies(pet)}</p>
              </div>
            </div>
            <div className="col-span-2 justify-self-start @min-[48rem]:col-span-1">
              <StatusPill status={pet.status} />
            </div>
            <div className="min-w-0 text-meta">
              <span className={LABEL}>Details</span>
              <p className="m-0 font-semibold">
                {shortAge(pet.age_months)} · {sizeLabel(pet.size)}
              </p>
            </div>
            <div className="text-right text-meta text-ink-2 tabular-nums @min-[48rem]:text-left">
              <span className={LABEL}>Listed</span>
              <p className="m-0">{formatDate(pet.created_at)}</p>
            </div>
            <div className="col-span-2 @min-[48rem]:col-span-1 @min-[48rem]:justify-self-end">
              <Link
                href={`/shelter/pets/${pet.id}`}
                aria-label={`Manage ${pet.name}`}
                className={buttonClasses({ size: "sm" })}
              >
                Manage
              </Link>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
