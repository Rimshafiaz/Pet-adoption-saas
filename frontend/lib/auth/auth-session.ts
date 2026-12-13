export type AuthStatus = "unknown" | "signed-in" | "signed-out";

export type AuthSnapshot = { readonly status: AuthStatus; readonly userId: string | null };

export type SessionLike = { user?: { id?: string } | null } | null;

export type AuthEventSource = {
  onAuthStateChange(callback: (event: string, session: SessionLike) => void): {
    data: { subscription: { unsubscribe(): void } };
  };
};

export const UNKNOWN_SESSION: AuthSnapshot = Object.freeze({ status: "unknown", userId: null });

export function createAuthSessionStore(connect: () => AuthEventSource) {
  let snapshot = UNKNOWN_SESSION;
  let stop: (() => void) | null = null;
  const listeners = new Set<() => void>();

  function apply(session: SessionLike) {
    const next: AuthSnapshot = session
      ? { status: "signed-in", userId: session.user?.id ?? null }
      : { status: "signed-out", userId: null };
    if (next.status === snapshot.status && next.userId === snapshot.userId) return;
    snapshot = Object.freeze(next);
    for (const listener of [...listeners]) listener();
  }

  return {
    subscribe(listener: () => void) {
      listeners.add(listener);
      if (!stop) {
        const { data } = connect().onAuthStateChange((_event, session) => apply(session));
        stop = () => data.subscription.unsubscribe();
      }
      return () => {
        listeners.delete(listener);
        if (listeners.size === 0 && stop) {
          stop();
          stop = null;
        }
      };
    },
    sync: apply,
    getSnapshot: () => snapshot,
  };
}

export type AuthSessionStore = ReturnType<typeof createAuthSessionStore>;
