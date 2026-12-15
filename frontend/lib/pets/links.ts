import { browseHref, type PetFilters, parseFilters } from "./filters";

export function detailHref(id: string, filters: PetFilters): string {
  const query = browseHref(filters).split("?")[1];
  return query ? `/pets/${id}?from=${encodeURIComponent(query)}` : `/pets/${id}`;
}

export function backHref(from: string | string[] | undefined): string {
  const value = typeof from === "string" ? from : "";
  return browseHref(parseFilters(Object.fromEntries(new URLSearchParams(value))));
}

export function resultSummary(total: number): string {
  if (total === 0) return "No pets available for adoption";
  return `${total} ${total === 1 ? "pet" : "pets"} available for adoption`;
}
