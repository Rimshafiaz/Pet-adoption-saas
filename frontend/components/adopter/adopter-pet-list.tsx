"use client";

import { useState, type ReactNode } from "react";

import { PetCard } from "@/components/pets/pet-card";
import type { PetRead } from "@/lib/api/types";

export function AdopterPetList({ pets, action }: { pets: PetRead[]; action?: (pet: PetRead) => ReactNode }) {
  const [now] = useState(() => new Date());
  return (
    <ul role="list" className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,15rem),1fr))] gap-5 p-0">
      {pets.map((pet) => (
        <li key={pet.id} className="grid min-w-0 content-start gap-2">
          <PetCard pet={pet} href={`/pets/${pet.id}`} now={now} />
          {action?.(pet)}
        </li>
      ))}
    </ul>
  );
}
