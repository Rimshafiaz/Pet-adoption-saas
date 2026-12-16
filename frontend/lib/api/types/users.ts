import type { UserRole } from "./enums";

export type ShelterProfileIn = {
  city: string;
  address?: string | null;
  phone?: string | null;
  contact_email?: string | null;
  description?: string | null;
};

export type ShelterProfileUpdate = {
  display_name: string;
  city: string;
  address: string;
  phone: string;
  contact_email: string;
  description?: string | null;
};

export type OnboardingRequest = {
  display_name: string;
  role: UserRole;
  shelter?: ShelterProfileIn | null;
};

export type ShelterRead = {
  city: string;
  address: string | null;
  phone: string | null;
  contact_email: string | null;
  description: string | null;
};

export type PublicShelterRead = {
  id: string;
  name: string;
  city: string;
  address: string | null;
  phone: string | null;
  contact_email: string | null;
  description: string | null;
};

export type UserRead = {
  id: string;
  email: string;
  display_name: string;
  role: UserRole;
  created_at: string;
  shelter: ShelterRead | null;
};
