import type { PetRead, PetSex, PetSize, SpayNeuterStatus, Species } from "@/lib/api/types";

const DAY_MS = 86_400_000;

const SPECIES_LABELS: Record<Species, string> = {
  dog: "Dog",
  cat: "Cat",
  rabbit: "Rabbit",
  bird: "Bird",
  other: "Other",
};

const SPECIES_PLURALS: Record<Species, string> = {
  dog: "Dogs",
  cat: "Cats",
  rabbit: "Rabbits",
  bird: "Birds",
  other: "Other",
};

const SIZE_LABELS: Record<PetSize, string> = {
  small: "Small",
  medium: "Medium",
  large: "Large",
  unknown: "Size unknown",
};

const SEX_LABELS: Record<PetSex, string> = { female: "Female", male: "Male", unknown: "Sex unknown" };

export const speciesLabel = (species: Species) => SPECIES_LABELS[species];
export const speciesPlural = (species: Species) => SPECIES_PLURALS[species];
export const sizeLabel = (size: PetSize) => SIZE_LABELS[size];
export const sexLabel = (sex: PetSex) => SEX_LABELS[sex];

export function breedOrSpecies(pet: Pick<PetRead, "breed" | "species">): string {
  return pet.breed?.trim() || speciesLabel(pet.species);
}

export function shortAge(months: number | null): string {
  if (months === null) return "Age unknown";
  if (months < 12) return `${months} mo`;
  const years = Math.floor(months / 12);
  const rest = months % 12;
  const yearPart = `${years} ${years === 1 ? "yr" : "yrs"}`;
  return rest ? `${yearPart} ${rest} mo` : yearPart;
}

export function longAge(months: number | null): string {
  if (months === null) return "Unknown";
  const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;
  if (months < 12) return plural(months, "month");
  const years = Math.floor(months / 12);
  const rest = months % 12;
  return rest ? `${plural(years, "year")} ${plural(rest, "month")}` : plural(years, "year");
}

export function cardFacts(pet: PetRead): string {
  return [breedOrSpecies(pet), shortAge(pet.age_months), sizeLabel(pet.size), sexLabel(pet.sex)].join(" · ");
}

export function daysListed(createdAt: string, now: Date): number {
  const created = new Date(createdAt);
  const startOf = (date: Date) => Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate());
  return Math.max(0, Math.round((startOf(now) - startOf(created)) / DAY_MS));
}

export function listedLabel(createdAt: string, now: Date): string {
  const days = daysListed(createdAt, now);
  if (days === 0) return "Listed today";
  if (days === 1) return "Listed yesterday";
  return `Listed ${days} days ago`;
}

const DATE_FORMAT = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

export function formatDate(isoDate: string): string {
  return DATE_FORMAT.format(new Date(isoDate.length === 10 ? `${isoDate}T00:00:00Z` : isoDate));
}

export function formatWeight(weightKg: string | null): string | null {
  if (weightKg === null) return null;
  const value = Number(weightKg);
  return Number.isFinite(value) ? `${value} kg` : null;
}

export function spayNeuterLabel(status: SpayNeuterStatus, sex: PetSex): string {
  if (status === "unknown") return "Unknown";
  const done = sex === "female" ? "Spayed" : sex === "male" ? "Neutered" : "Spayed or neutered";
  if (status === "yes") return done;
  return sex === "female" ? "Not spayed" : sex === "male" ? "Not neutered" : "Not spayed or neutered";
}

export function selectFeatured<T extends Pick<PetRead, "id" | "created_at">>(items: readonly T[]) {
  if (items.length < 3) return { featured: null, rest: [...items] };
  let featured = items[0];
  for (const item of items) {
    const older = Date.parse(item.created_at) < Date.parse(featured.created_at);
    const tie = item.created_at === featured.created_at && item.id < featured.id;
    if (older || tie) featured = item;
  }
  return { featured, rest: items.filter((item) => item !== featured) };
}
