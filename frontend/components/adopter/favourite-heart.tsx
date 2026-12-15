"use client";

import { useFavourites } from "@/components/adopter/favourites-provider";
import { favouriteLabel } from "@/lib/adopter/favourites";
import { cx } from "@/lib/cx";

export function FavouriteHeart({ petId, petName }: { petId: string; petName: string }) {
  const favourites = useFavourites();
  if (!favourites) return null;
  const on = favourites.ids.has(petId);
  const busy = favourites.pending.has(petId);
  const error = favourites.error?.petId === petId ? favourites.error.message : null;
  return (
    <div className="absolute top-2.5 right-2.5 z-10 grid max-w-[calc(100%-1.25rem)] justify-items-end gap-1.5">
      <button
        type="button"
        aria-label={favouriteLabel(petName)}
        aria-pressed={on}
        aria-disabled={busy || undefined}
        onClick={() => {
          if (!busy) favourites.toggle(petId, petName);
        }}
        className={cx(
          "grid size-11 place-items-center rounded-full bg-paper shadow-[0_1px_0_rgb(0_0_0/0.15)] transition-colors hover:bg-cream focus-visible:shadow-focus-ring focus-visible:outline-none",
          on ? "text-coral-ink" : "text-ink",
          busy && "cursor-progress",
        )}
      >
        <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="M12 20.5s-7.5-4.6-9.2-9.4C1.7 7.9 3.6 4.5 7 4.5c2 0 3.5 1.1 5 3 1.5-1.9 3-3 5-3 3.4 0 5.3 3.4 4.2 6.6-1.7 4.8-9.2 9.4-9.2 9.4Z"
            fill={on ? "currentColor" : "none"}
            stroke="currentColor"
            strokeWidth="2"
            strokeLinejoin="round"
          />
        </svg>
      </button>
      {error && (
        <p role="alert" className="m-0 rounded-control bg-red-tint px-3 py-2 text-label font-bold text-red">
          {error}
        </p>
      )}
    </div>
  );
}
