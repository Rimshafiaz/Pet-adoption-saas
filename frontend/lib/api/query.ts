export type QueryValue = string | number | boolean | null | undefined;

export type QueryParams = Record<string, QueryValue>;

function isPresent(value: QueryValue): value is string | number | boolean {
  if (value === undefined || value === null || value === "") return false;
  return typeof value !== "number" || Number.isFinite(value);
}

export function toQuery(params: QueryParams): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (isPresent(value)) search.append(key, String(value));
  }
  const query = search.toString();
  return query ? `?${query}` : "";
}
