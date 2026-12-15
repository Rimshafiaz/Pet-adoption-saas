import Link from "next/link";

import { PetPhoto } from "@/components/pets/pet-photo";
import { StatusPill } from "@/components/ui/status-pill";
import type { PetRead } from "@/lib/api/types";
import { breedOrSpecies, formatDate, shortAge, sizeLabel } from "@/lib/pets/format";

const HEAD = "text-[11px] font-extrabold tracking-[0.09em] text-ink-3 uppercase";
const LABEL = "text-[11px] font-extrabold tracking-[0.08em] text-ink-3 uppercase @min-[44rem]:hidden";

export function PetTable({ pets }: { pets: PetRead[] }) {
  return (
    <div className="@container rounded-card bg-paper px-4">
      <div
        aria-hidden="true"
        className={`hidden grid-cols-[minmax(0,2.2fr)_7rem_minmax(0,1fr)_8rem_6.5rem] gap-4 py-3.5 @min-[44rem]:grid ${HEAD}`}
      >
        <span>Pet</span>
        <span>Status</span>
        <span>Details</span>
        <span>Listed</span>
        <span className="sr-only">Actions</span>
      </div>
      <ul role="list" className="m-0 list-none divide-y divide-rule p-0 @min-[44rem]:border-t @min-[44rem]:border-rule">
        {pets.map((pet) => (
          <li
            key={pet.id}
            className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-3 py-4 @min-[44rem]:grid-cols-[minmax(0,2.2fr)_7rem_minmax(0,1fr)_8rem_6.5rem] @min-[44rem]:py-2.5"
          >
            <div className="flex min-w-0 items-center gap-3">
              <PetPhoto
                src={pet.primary_photo_url}
                alt=""
                name={pet.name}
                species={pet.species}
                sizes="46px"
                className="size-[46px] shrink-0 rounded-control [&_span]:hidden"
              />
              <div className="min-w-0">
                <p className="m-0 font-display text-[17px] leading-tight font-extrabold [overflow-wrap:anywhere]">
                  {pet.name}
                </p>
                <p className="m-0 truncate text-[13px] text-ink-2">{breedOrSpecies(pet)}</p>
              </div>
            </div>
            <div className="justify-self-end @min-[44rem]:justify-self-start">
              <StatusPill status={pet.status} />
            </div>
            <div className="min-w-0 text-sm">
              <span className={LABEL}>Details</span>
              <p className="m-0 font-semibold">
                {shortAge(pet.age_months)} · {sizeLabel(pet.size)}
              </p>
            </div>
            <div className="text-right text-sm text-ink-2 tabular-nums @min-[44rem]:text-left">
              <span className={LABEL}>Listed</span>
              <p className="m-0">{formatDate(pet.created_at)}</p>
            </div>
            <div className="col-span-2 @min-[44rem]:col-span-1 @min-[44rem]:justify-self-end">
              <Link
                href={`/shelter/pets/${pet.id}`}
                aria-label={`Manage ${pet.name}`}
                className="inline-flex h-11 items-center justify-center rounded-control bg-sand px-4 text-sm font-extrabold no-underline shadow-lip hover:bg-sand-2 nav:h-[34px] nav:px-3.5 nav:text-[13px]"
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
