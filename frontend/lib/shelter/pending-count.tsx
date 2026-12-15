"use client";

import { usePathname } from "next/navigation";
import { createContext, use, useCallback, useEffect, useState, type ReactNode } from "react";

import { api } from "@/lib/api/client";

type PendingCount = { count: number | null; refresh: () => void };

const PendingCountContext = createContext<PendingCount>({ count: null, refresh: () => {} });

export function PendingCountProvider({ enabled = true, children }: { enabled?: boolean; children: ReactNode }) {
  const pathname = usePathname();
  const [count, setCount] = useState<number | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    if (!enabled) return;
    let active = true;
    api.shelterApplications({ status: "pending", limit: 1, offset: 0 }).then(
      (data) => {
        if (active) setCount(data.total);
      },
      () => {
        if (active) setCount(null);
      },
    );
    return () => {
      active = false;
    };
  }, [enabled, pathname, version]);

  const refresh = useCallback(() => setVersion((value) => value + 1), []);
  return <PendingCountContext value={{ count, refresh }}>{children}</PendingCountContext>;
}

export function usePendingCount(): PendingCount {
  return use(PendingCountContext);
}
