import { cache } from "react";

import { ApiError, apiRequest } from "@/lib/api/request";
import type { PetDetail, PetListResponse } from "@/lib/api/types";

import { apiQuery, type PetFilters } from "./filters";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function getPets(filters: PetFilters): Promise<PetListResponse> {
  return apiRequest<PetListResponse>("/pets", { query: apiQuery(filters), cache: "no-store" });
}

export const getPet = cache(async (id: string): Promise<PetDetail | null> => {
  if (!UUID.test(id)) return null;
  try {
    return await apiRequest<PetDetail>(`/pets/${id}`, { cache: "no-store" });
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) return null;
    throw error;
  }
});
