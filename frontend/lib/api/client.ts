import { apiRequest } from "@/lib/api/request";
import type {
  OnboardingRequest,
  PetCreate,
  PetDetail,
  PetListResponse,
  PetRead,
  PetStatus,
  PetUpdate,
  PhotoRead,
  ShelterDashboard,
  CheckupCreate,
  CheckupRead,
  CheckupUpdate,
  VaccinationCreate,
  VaccinationRead,
  VaccinationUpdate,
  UserRead,
} from "@/lib/api/types";
import { createClient } from "@/lib/supabase/client";

type AuthedOptions = Omit<Parameters<typeof apiRequest>[1], "token">;

type TokenSource = () => Promise<string | undefined>;

export function createAuthedRequest(getToken: TokenSource) {
  return async function authedRequest<T>(path: string, options: AuthedOptions = {}): Promise<T> {
    return apiRequest<T>(path, { ...options, token: await getToken() });
  };
}

async function browserSessionToken(): Promise<string | undefined> {
  const { data } = await createClient().auth.getSession();
  return data.session?.access_token;
}

export const authedRequest = createAuthedRequest(browserSessionToken);

type AuthedRequest = ReturnType<typeof createAuthedRequest>;

export function createApi(request: AuthedRequest) {
  return {
    me: () => request<UserRead>("/me"),
    onboard: (body: OnboardingRequest) => request<UserRead>("/onboarding", { method: "POST", body }),
    addVaccination: (petId: string, body: VaccinationCreate) =>
      request<VaccinationRead>(`/pets/${encodeURIComponent(petId)}/vaccinations`, { method: "POST", body }),
    updateVaccination: (petId: string, id: string, body: VaccinationUpdate) =>
      request<VaccinationRead>(`/pets/${encodeURIComponent(petId)}/vaccinations/${encodeURIComponent(id)}`, {
        method: "PATCH",
        body,
      }),
    deleteVaccination: (petId: string, id: string) =>
      request<void>(`/pets/${encodeURIComponent(petId)}/vaccinations/${encodeURIComponent(id)}`, { method: "DELETE" }),
    addCheckup: (petId: string, body: CheckupCreate) =>
      request<CheckupRead>(`/pets/${encodeURIComponent(petId)}/checkups`, { method: "POST", body }),
    updateCheckup: (petId: string, id: string, body: CheckupUpdate) =>
      request<CheckupRead>(`/pets/${encodeURIComponent(petId)}/checkups/${encodeURIComponent(id)}`, {
        method: "PATCH",
        body,
      }),
    deleteCheckup: (petId: string, id: string) =>
      request<void>(`/pets/${encodeURIComponent(petId)}/checkups/${encodeURIComponent(id)}`, { method: "DELETE" }),
    shelterDashboard: () => request<ShelterDashboard>("/shelter/dashboard", { cache: "no-store" }),
    shelterPets: (query: { status?: PetStatus | null; limit: number; offset: number }) =>
      request<PetListResponse>("/shelter/pets", { query, cache: "no-store" }),
    shelterPet: (id: string) => request<PetDetail>(`/shelter/pets/${encodeURIComponent(id)}`, { cache: "no-store" }),
    createPet: (body: PetCreate) => request<PetRead>("/pets", { method: "POST", body }),
    updatePet: (id: string, body: PetUpdate) =>
      request<PetRead>(`/pets/${encodeURIComponent(id)}`, { method: "PATCH", body }),
    archivePet: (id: string) => request<PetRead>(`/pets/${encodeURIComponent(id)}/archive`, { method: "POST" }),
    uploadPhoto: (id: string, file: File) => {
      const body = new FormData();
      body.append("file", file);
      return request<PhotoRead>(`/pets/${encodeURIComponent(id)}/photos`, { method: "POST", body });
    },
    deletePhoto: (id: string, photoId: string) =>
      request<void>(`/pets/${encodeURIComponent(id)}/photos/${encodeURIComponent(photoId)}`, { method: "DELETE" }),
    setPrimaryPhoto: (id: string, photoId: string) =>
      request<PhotoRead>(`/pets/${encodeURIComponent(id)}/photos/${encodeURIComponent(photoId)}/primary`, {
        method: "POST",
      }),
  };
}

export const api = createApi(authedRequest);
