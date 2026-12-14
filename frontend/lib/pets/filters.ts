import type { QueryParams } from "@/lib/api/query";
import type { PetSex, PetSize, Species } from "@/lib/api/types";

export const PAGE_SIZE = 24;
const MAX_PAGE = 10_000;

export const SPECIES: readonly Species[] = ["dog", "cat", "rabbit", "bird", "other"];
export const SIZES: readonly PetSize[] = ["small", "medium", "large", "unknown"];
export const SEXES: readonly PetSex[] = ["female", "male", "unknown"];
export const LISTING_STATUSES = ["available", "reserved", "adopted"] as const;
export type ListingStatus = (typeof LISTING_STATUSES)[number];

export const AGE_BANDS = {
  baby: { label: "Under 1 year", min: 0, max: 11 },
  young: { label: "1–3 years", min: 12, max: 35 },
  adult: { label: "3–8 years", min: 36, max: 95 },
  senior: { label: "8+ years", min: 96, max: null },
} as const;
export type AgeBand = keyof typeof AGE_BANDS;
export const AGE_BAND_KEYS = Object.keys(AGE_BANDS) as AgeBand[];

export type PetFilters = {
  species: Species | null;
  size: PetSize | null;
  sex: PetSex | null;
  age: AgeBand | null;
  status: ListingStatus;
  page: number;
};

export const DEFAULT_FILTERS: PetFilters = Object.freeze({
  species: null,
  size: null,
  sex: null,
  age: null,
  status: "available",
  page: 1,
});

export type SearchParams = Record<string, string | string[] | undefined>;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function oneOf<T extends string>(allowed: readonly T[], value: string | undefined): T | null {
  return value !== undefined && (allowed as readonly string[]).includes(value) ? (value as T) : null;
}

function parsePage(value: string | undefined): number {
  if (value === undefined || !/^\d{1,6}$/.test(value)) return 1;
  const page = Number(value);
  return page >= 1 ? Math.min(page, MAX_PAGE) : 1;
}

export function parseFilters(params: SearchParams): PetFilters {
  return {
    species: oneOf(SPECIES, first(params.species)),
    size: oneOf(SIZES, first(params.size)),
    sex: oneOf(SEXES, first(params.sex)),
    age: oneOf(AGE_BAND_KEYS, first(params.age)),
    status: oneOf(LISTING_STATUSES, first(params.status)) ?? "available",
    page: parsePage(first(params.page)),
  };
}

export function browseHref(filters: PetFilters, changes: Partial<PetFilters> = {}): string {
  const filterChanged = Object.keys(changes).some((key) => key !== "page");
  const next: PetFilters = { ...filters, ...changes, page: changes.page ?? (filterChanged ? 1 : filters.page) };
  const search = new URLSearchParams();
  if (next.species) search.set("species", next.species);
  if (next.size) search.set("size", next.size);
  if (next.sex) search.set("sex", next.sex);
  if (next.age) search.set("age", next.age);
  if (next.status !== DEFAULT_FILTERS.status) search.set("status", next.status);
  if (next.page > 1) search.set("page", String(next.page));
  const query = search.toString();
  return query ? `/pets?${query}` : "/pets";
}

export function apiQuery(filters: PetFilters): QueryParams {
  const band = filters.age ? AGE_BANDS[filters.age] : null;
  return {
    species: filters.species,
    size: filters.size,
    sex: filters.sex,
    min_age_months: band?.min,
    max_age_months: band?.max,
    status: filters.status,
    limit: PAGE_SIZE,
    offset: (filters.page - 1) * PAGE_SIZE,
  };
}

export function activeFilterCount(filters: PetFilters): number {
  return (
    [filters.species, filters.size, filters.sex, filters.age].filter(Boolean).length +
    (filters.status !== DEFAULT_FILTERS.status ? 1 : 0)
  );
}

export function pageCount(total: number): number {
  return Math.max(1, Math.ceil(total / PAGE_SIZE));
}
