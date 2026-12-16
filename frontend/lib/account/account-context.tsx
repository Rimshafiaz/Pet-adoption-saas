"use client";

import { createContext, use, useCallback, useEffect, useRef, useState, type ReactNode } from "react";

import { createAccountLoader } from "@/lib/account/account-loader";
import type { AccountState } from "@/lib/account/guard";
import { api } from "@/lib/api/client";
import type { UserRead } from "@/lib/api/types";
import { useAuthSession } from "@/lib/auth/session";

type AccountLoader = ReturnType<typeof createAccountLoader>;

type AccountValue = { state: AccountState; retry: () => void; replaceUser: (user: UserRead) => void };

const AccountContext = createContext<AccountValue | null>(null);

export function AccountProvider({ children }: { children: ReactNode }) {
  const session = useAuthSession();
  const [state, setState] = useState<AccountState>({ status: "loading" });
  const loader = useRef<AccountLoader | null>(null);

  useEffect(() => {
    const created = createAccountLoader({ fetchMe: () => api.me(), onChange: setState });
    loader.current = created;
    return () => {
      created.dispose();
      loader.current = null;
    };
  }, []);

  useEffect(() => {
    loader.current?.session(session);
  }, [session]);

  const retry = useCallback(() => loader.current?.retry(), []);
  const replaceUser = useCallback((user: UserRead) => loader.current?.replace(user), []);

  return <AccountContext value={{ state, retry, replaceUser }}>{children}</AccountContext>;
}

export function useAccount(): AccountValue {
  const value = use(AccountContext);
  if (!value) throw new Error("useAccount must be used inside AccountProvider");
  return value;
}

export function useReadyUser(): UserRead {
  const { state } = useAccount();
  if (state.status !== "ready") throw new Error("useReadyUser must be used inside a rendered RequireAccount");
  return state.user;
}
