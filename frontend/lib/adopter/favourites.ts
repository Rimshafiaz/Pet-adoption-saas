import { classifyRequestError } from "@/lib/shelter/requests";

export type FavouriteFailure =
  | { kind: "signed-out" }
  | { kind: "onboarding" }
  | { kind: "gone"; message: string }
  | { kind: "message"; message: string };

export function favouriteFailure(error: unknown, petName: string): FavouriteFailure {
  const failure = classifyRequestError(error);
  if (failure.kind === "signed-out" || failure.kind === "onboarding") return failure;
  if (failure.kind === "not-found") return { kind: "gone", message: `${petName} is no longer available.` };
  return { kind: "message", message: `Couldn’t update ${petName}. ${failure.message}` };
}

export function withFavourite(ids: ReadonlySet<string>, petId: string, on: boolean): ReadonlySet<string> {
  if (ids.has(petId) === on) return ids;
  const next = new Set(ids);
  if (on) next.add(petId);
  else next.delete(petId);
  return next;
}

export function favouriteLabel(petName: string): string {
  return `Save ${petName} to favourites`;
}

export function favouriteAnnouncement(petName: string, on: boolean): string {
  return on ? `${petName} saved to your favourites.` : `${petName} removed from your favourites.`;
}
