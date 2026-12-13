import type { SessionLike } from "./auth-session";
import { SignOutError, signOut, type SignOutClient } from "./sign-out";

export type LogOutPhase = "idle" | "pending" | "failed" | "signed-out";

export type LogOutState = { readonly phase: LogOutPhase; readonly error: string | null };

export const IDLE_LOG_OUT: LogOutState = Object.freeze({ phase: "idle", error: null });

export function createLogOutController(deps: {
  connect: () => SignOutClient;
  navigate: (destination: string) => void;
  syncSession: (session: SessionLike) => void;
}) {
  let state = IDLE_LOG_OUT;
  const listeners = new Set<() => void>();

  function set(next: LogOutState) {
    state = Object.freeze(next);
    for (const listener of [...listeners]) listener();
  }

  async function logOut(destination: string): Promise<void> {
    if (state.phase === "pending" || state.phase === "signed-out") return;
    set({ phase: "pending", error: null });
    let auth: SignOutClient | null = null;
    try {
      auth = deps.connect();
      await signOut(auth);
    } catch (failure) {
      const stored = auth ? await storedSession(auth) : undefined;
      if (stored !== null) {
        if (stored) deps.syncSession(stored);
        const error = failure instanceof SignOutError ? failure : new SignOutError([failure]);
        set({ phase: "failed", error: error.message });
        return;
      }
    }
    set({ phase: "signed-out", error: null });
    deps.navigate(destination);
  }

  return {
    logOut,
    dismiss() {
      if (state.phase === "failed") set(IDLE_LOG_OUT);
    },
    subscribe(listener: () => void) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    getSnapshot: () => state,
  };
}

async function storedSession(auth: SignOutClient): Promise<SessionLike | undefined> {
  try {
    const { data } = await auth.getSession();
    return (data.session as SessionLike) ?? null;
  } catch {
    return undefined;
  }
}

export type LogOutController = ReturnType<typeof createLogOutController>;
