export type UserRole = "adopter" | "shelter";

export type ShelterProfile = {
  city: string;
  phone: string | null;
  description: string | null;
};

export type UserProfile = {
  id: string;
  email: string;
  display_name: string;
  role: UserRole;
  created_at: string;
  shelter: ShelterProfile | null;
};
