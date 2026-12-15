import type { PetRead } from "@/lib/api/types";
import { selectFeatured } from "@/lib/pets/format";

import { PetCard } from "./pet-card";

export function PetGrid({ pets, now, hrefFor }: { pets: PetRead[]; now: Date; hrefFor: (pet: PetRead) => string }) {
  const { featured, rest } = selectFeatured(pets);
  return (
    <div className="@container">
      <ul
        role="list"
        className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,max(18rem,calc((100%-4.5rem)/4))),1fr))] gap-6 p-0"
      >
        {featured && (
          <li className="min-w-0 @min-[76.5rem]:col-span-2 @min-[76.5rem]:row-span-2">
            <PetCard pet={featured} href={hrefFor(featured)} now={now} featured />
          </li>
        )}
        {rest.map((pet) => (
          <li key={pet.id} className="min-w-0">
            <PetCard pet={pet} href={hrefFor(pet)} now={now} />
          </li>
        ))}
      </ul>
    </div>
  );
}
