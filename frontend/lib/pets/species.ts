import type { Species } from "@/lib/api/types";

export const SPECIES_PLATE: Record<Species, string> = {
  dog: "bg-yellow",
  cat: "bg-coral",
  rabbit: "bg-sage",
  bird: "bg-sky",
  other: "bg-sand-2",
};

export const SPECIES_PHOTO: Record<Species, string> = {
  dog: "bg-photo-dog",
  cat: "bg-photo-cat",
  rabbit: "bg-photo-rabbit",
  bird: "bg-photo-bird",
  other: "bg-photo-other",
};
