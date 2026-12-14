import type { PetDetail, PetRead } from "@/lib/api/types";

export function pet(overrides: Partial<PetRead> = {}): PetRead {
  return {
    id: "00000000-0000-4000-8000-000000000001",
    shelter_id: "00000000-0000-4000-8000-0000000000aa",
    name: "Biscuit",
    species: "dog",
    breed: "Beagle mix",
    sex: "male",
    age_months: 26,
    size: "medium",
    description: null,
    temperament: null,
    spay_neuter_status: "yes",
    medical_conditions: null,
    status: "available",
    primary_photo_url: null,
    created_at: "2026-11-01T10:00:00Z",
    updated_at: "2026-11-01T10:00:00Z",
    ...overrides,
  };
}

export function petDetail(overrides: Partial<PetDetail> = {}): PetDetail {
  return {
    ...pet(),
    photos: [],
    vaccinations: [],
    health_checkups: [],
    last_checkup_date: null,
    next_checkup_date: null,
    ...overrides,
  };
}
