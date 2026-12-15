"use client";

import { useState, type ReactNode } from "react";

import { PetCard } from "@/components/pets/pet-card";
import type { PetRead } from "@/lib/api/types";

export function AdopterPetList({ pets, action }: { pets: PetRead[]; action?: (pet: PetRead) => ReactNode }) {
  const [now] = useState(() => new Date());
  return (
    <ul role="list" className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,max(18rem,calc((100%-4.5rem)/4))),1fr))] gap-6 p-0">
      {pets.map((pet) => (
        <li key={pet.id} className="grid min-w-0 grid-rows-[1fr_auto] gap-3">
          <PetCard pet={pet} href={`/pets/${pet.id}`} now={now} roomy />
          {action?.(pet)}
        </li>
      ))}
    </ul>
  );
}
