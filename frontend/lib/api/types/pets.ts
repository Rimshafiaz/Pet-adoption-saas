import type { PetSex, PetSize, PetStatus, SpayNeuterStatus, Species } from "./enums";
import type { CheckupRead, VaccinationRead } from "./health";
import type { PhotoRead } from "./photos";
import type { PublicShelterRead } from "./users";

export type PetCreate = {
  name: string;
  species: Species;
  breed?: string | null;
  sex: PetSex;
  age_months?: number | null;
  size: PetSize;
  description?: string | null;
  temperament?: string | null;
  spay_neuter_status?: SpayNeuterStatus;
  medical_conditions?: string | null;
};

export type PetUpdate = {
  name?: string;
  species?: Species;
  breed?: string | null;
  sex?: PetSex;
  age_months?: number | null;
  size?: PetSize;
  description?: string | null;
  temperament?: string | null;
  spay_neuter_status?: SpayNeuterStatus;
  medical_conditions?: string | null;
};

export type PetRead = {
  id: string;
  shelter_id: string;
  name: string;
  species: Species;
  breed: string | null;
  sex: PetSex;
  age_months: number | null;
  size: PetSize;
  description: string | null;
  temperament: string | null;
  spay_neuter_status: SpayNeuterStatus;
  medical_conditions: string | null;
  status: PetStatus;
  primary_photo_url: string | null;
  created_at: string;
  updated_at: string;
};

export type PetDetail = PetRead & {
  photos: PhotoRead[];
  vaccinations: VaccinationRead[];
  health_checkups: CheckupRead[];
  last_checkup_date: string | null;
  next_checkup_date: string | null;
};

export type PublicPetDetail = PetDetail & {
  shelter: PublicShelterRead;
};

export type PetListResponse = {
  items: PetRead[];
  total: number;
  limit: number;
  offset: number;
};
