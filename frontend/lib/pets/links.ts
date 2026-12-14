import { browseHref, type ListingStatus, type PetFilters, parseFilters } from "./filters";

export function detailHref(id: string, filters: PetFilters): string {
  const query = browseHref(filters).split("?")[1];
  return query ? `/pets/${id}?from=${encodeURIComponent(query)}` : `/pets/${id}`;
}

export function backHref(from: string | string[] | undefined): string {
  const value = typeof from === "string" ? from : "";
  return browseHref(parseFilters(Object.fromEntries(new URLSearchParams(value))));
}

const STATUS_WORDS: Record<ListingStatus, string> = {
  available: "available for adoption",
  reserved: "reserved",
  adopted: "adopted",
};

export function resultSummary(total: number, status: ListingStatus): string {
  if (total === 0) return `No pets ${STATUS_WORDS[status]}`;
  return `${total} ${total === 1 ? "pet" : "pets"} ${STATUS_WORDS[status]}`;
}
