"use client";

import { useSyncExternalStore } from "react";

import { createClient } from "@/lib/supabase/client";

import { UNKNOWN_SESSION, createAuthSessionStore, type AuthSnapshot } from "./auth-session";
import { IDLE_LOG_OUT, createLogOutController, type LogOutState } from "./log-out";
import { reloadAt } from "./sign-out";

const authSession = createAuthSessionStore(() => createClient().auth);

const logOutController = createLogOutController({
  connect: () => createClient().auth,
  navigate: reloadAt,
  syncSession: authSession.sync,
});

export function useAuthSession(): AuthSnapshot {
  return useSyncExternalStore(authSession.subscribe, authSession.getSnapshot, () => UNKNOWN_SESSION);
}

export type LogOutHandle = LogOutState & { logOut: (destination: string) => Promise<void>; dismiss: () => void };

export function useLogOut(): LogOutHandle {
  const state = useSyncExternalStore(logOutController.subscribe, logOutController.getSnapshot, () => IDLE_LOG_OUT);
  return { ...state, logOut: logOutController.logOut, dismiss: logOutController.dismiss };
}
