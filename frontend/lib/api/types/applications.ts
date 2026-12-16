import type { ApplicationStatus, HousingType, PetStatus, Species } from "./enums";

export type AdoptionApplicationCreate = {
  housing_type: HousingType;
  has_garden?: boolean | null;
  other_pets?: string | null;
  experience?: string | null;
  message?: string | null;
  city?: string | null;
  contact_phone?: string | null;
};

export type ShelterDecision = {
  shelter_notes?: string | null;
};

export type ApplicationPetSummary = {
  id: string;
  name: string;
  species: Species;
  status: PetStatus;
};

export type ApplicantSummary = {
  id: string;
  display_name: string;
  email: string;
};

export type AdoptionApplicationRead = {
  id: string;
  pet: ApplicationPetSummary;
  status: ApplicationStatus;
  housing_type: HousingType;
  has_garden: boolean | null;
  other_pets: string | null;
  experience: string | null;
  message: string | null;
  city: string | null;
  contact_phone: string | null;
  decided_at: string | null;
  created_at: string;
};

export type ShelterAdoptionApplicationRead = AdoptionApplicationRead & {
  applicant: ApplicantSummary;
  shelter_notes: string | null;
};

export type ShelterAdoptionApplicationList = {
  items: ShelterAdoptionApplicationRead[];
  total: number;
  limit: number;
  offset: number;
};
