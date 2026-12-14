"use client";

import { createContext, use, useCallback, useEffect, useRef, useState, type ReactNode } from "react";

import { useAccount } from "@/lib/account/account-context";
import { favouriteAnnouncement, favouriteFailure, withFavourite } from "@/lib/adopter/favourites";
import { api } from "@/lib/api/client";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";

type Favourites = {
  ids: ReadonlySet<string>;
  pending: ReadonlySet<string>;
  error: { petId: string; message: string } | null;
  toggle: (petId: string, petName: string) => void;
};

export const FavouritesContext = createContext<Favourites | null>(null);

type Loaded = { adopterId: string; ids: ReadonlySet<string> };

export function FavouritesProvider({ children }: { children: ReactNode }) {
  const { state } = useAccount();
  const adopterId = state.status === "ready" && state.user.role === "adopter" ? state.user.id : null;
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [pending, setPending] = useState<ReadonlySet<string>>(new Set());
  const [error, setError] = useState<Favourites["error"]>(null);
  const [announcement, setAnnouncement] = useState("");
  const inFlight = useRef(new Set<string>());

  useEffect(() => {
    if (!adopterId) return;
    let active = true;
    api.myFavourites().then(
      (pets) => {
        if (active) setLoaded({ adopterId, ids: new Set(pets.map((pet) => pet.id)) });
      },
      () => {},
    );
    return () => {
      active = false;
    };
  }, [adopterId]);

  const current = adopterId && loaded?.adopterId === adopterId ? loaded : null;

  const toggle = useCallback(
    (petId: string, petName: string) => {
      if (!current || inFlight.current.has(petId)) return;
      const on = !current.ids.has(petId);
      const owner = current.adopterId;
      const update = (change: (ids: ReadonlySet<string>) => ReadonlySet<string>) =>
        setLoaded((value) => (value && value.adopterId === owner ? { ...value, ids: change(value.ids) } : value));
      inFlight.current.add(petId);
      setPending(new Set(inFlight.current));
      setError(null);
      update((ids) => withFavourite(ids, petId, on));
      (on ? api.addFavourite(petId) : api.removeFavourite(petId))
        .then(
          () => setAnnouncement(favouriteAnnouncement(petName, on)),
          (caught: unknown) => {
            const failure = favouriteFailure(caught, petName);
            if (failure.kind === "signed-out")
              return reloadAt(loginHref(window.location.pathname + window.location.search));
            if (failure.kind === "onboarding") return reloadAt("/onboarding");
            update((ids) => withFavourite(ids, petId, failure.kind === "gone" ? false : !on));
            setError({ petId, message: failure.message });
          },
        )
        .finally(() => {
          inFlight.current.delete(petId);
          setPending(new Set(inFlight.current));
        });
    },
    [current],
  );

  return (
    <FavouritesContext value={current ? { ids: current.ids, pending, error, toggle } : null}>
      {children}
      <p role="status" className="sr-only">
        {announcement}
      </p>
    </FavouritesContext>
  );
}

export function useFavourites(): Favourites | null {
  return use(FavouritesContext);
}
