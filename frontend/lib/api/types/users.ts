import type { UserRole } from "./enums";

export type ShelterProfileIn = {
  city: string;
  phone?: string | null;
  description?: string | null;
};

export type OnboardingRequest = {
  display_name: string;
  role: UserRole;
  shelter?: ShelterProfileIn | null;
};

export type ShelterRead = {
  city: string;
  phone: string | null;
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
