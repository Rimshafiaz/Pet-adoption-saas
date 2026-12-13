export type VaccinationCreate = {
  vaccine_name: string;
  administered_on: string;
  next_due_on?: string | null;
  administered_by?: string | null;
};

export type VaccinationUpdate = {
  vaccine_name?: string;
  administered_on?: string;
  next_due_on?: string | null;
  administered_by?: string | null;
};

export type VaccinationRead = {
  id: string;
  vaccine_name: string;
  administered_on: string;
  next_due_on: string | null;
  administered_by: string | null;
  created_at: string;
};

export type CheckupCreate = {
  checkup_date: string;
  vet_name?: string | null;
  weight_kg?: number | string | null;
  vet_notes?: string | null;
  next_checkup_date?: string | null;
};

export type CheckupUpdate = {
  checkup_date?: string;
  vet_name?: string | null;
  weight_kg?: number | string | null;
  vet_notes?: string | null;
  next_checkup_date?: string | null;
};

export type CheckupRead = {
  id: string;
  checkup_date: string;
  vet_name: string | null;
  weight_kg: string | null;
  vet_notes: string | null;
  next_checkup_date: string | null;
  created_at: string;
};
