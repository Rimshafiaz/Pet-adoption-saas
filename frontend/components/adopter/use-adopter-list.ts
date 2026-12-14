"use client";

import { useCallback, useEffect, useState } from "react";

import { adopterFailure } from "@/lib/adopter/applications";
import { reloadAt } from "@/lib/auth/sign-out";
import { loginHref } from "@/lib/auth/redirect";

export type ListState<T> = { kind: "loading" } | { kind: "error"; message: string } | { kind: "ready"; items: T[] };

export function useAdopterList<T>(load: () => Promise<T[]>, path: string) {
  const [state, setState] = useState<ListState<T>>({ kind: "loading" });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let active = true;
    load().then(
      (items) => {
        if (active) setState({ kind: "ready", items });
      },
      (error: unknown) => {
        if (!active) return;
        const failure = adopterFailure(error);
        if (failure.kind === "signed-out") return reloadAt(loginHref(path));
        if (failure.kind === "onboarding") return reloadAt("/onboarding");
        setState({ kind: "error", message: failure.kind === "message" ? failure.message : "Something went wrong." });
      },
    );
    return () => {
      active = false;
    };
  }, [load, path, version]);

  const reload = useCallback(() => setVersion((count) => count + 1), []);
  const retry = useCallback(() => {
    setState({ kind: "loading" });
    setVersion((count) => count + 1);
  }, []);

  return { state, reload, retry };
}
