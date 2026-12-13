import type { ShelterAdoptionApplicationRead } from "./applications";
import type { PetStatus } from "./enums";

export type PetStatusCounts = {
  available: number;
  reserved: number;
  adopted: number;
  archived: number;
};

export type ApplicationStatusCounts = {
  pending: number;
  approved: number;
  adopted: number;
  rejected: number;
  withdrawn: number;
};

export type UpcomingCheckup = {
  pet_id: string;
  pet_name: string;
  pet_status: PetStatus;
  last_checkup_date: string;
  next_checkup_date: string;
  overdue: boolean;
};

export type OverdueVaccination = {
  pet_id: string;
  pet_name: string;
  vaccine_name: string;
  administered_on: string;
  next_due_on: string;
};

export type ShelterDashboard = {
  pets: PetStatusCounts;
  applications: ApplicationStatusCounts;
  recent_applications: ShelterAdoptionApplicationRead[];
  upcoming_checkups: UpcomingCheckup[];
  overdue_vaccinations: OverdueVaccination[];
};
