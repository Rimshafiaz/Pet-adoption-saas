import type { UserRead } from "@/lib/api/types";
import type { AuthSnapshot } from "@/lib/auth/auth-session";

import { accountStateFromError, type AccountState } from "./guard";

export function createAccountLoader(deps: {
  fetchMe: () => Promise<UserRead>;
  onChange: (state: AccountState) => void;
}) {
  let state: AccountState = { status: "loading" };
  let generation = 0;
  let disposed = false;
  let loadedFor: string | null | undefined;

  function set(next: AccountState) {
    state = next;
    deps.onChange(next);
  }

  function load() {
    const request = ++generation;
    if (state.status !== "loading") set({ status: "loading" });
    deps.fetchMe().then(
      (user) => {
        if (request === generation) set({ status: "ready", user });
      },
      (error: unknown) => {
        if (request === generation) set(accountStateFromError(error));
      },
    );
  }

  return {
    session(snapshot: AuthSnapshot) {
      if (disposed || snapshot.status === "unknown") return;
      if (snapshot.status === "signed-out") {
        generation++;
        loadedFor = null;
        if (state.status !== "signed-out") set({ status: "signed-out" });
        return;
      }
      if (loadedFor === snapshot.userId) return;
      loadedFor = snapshot.userId;
      load();
    },
    replace(user: UserRead) {
      if (disposed || loadedFor !== user.id) return;
      generation++;
      set({ status: "ready", user });
    },
    retry() {
      if (!disposed && typeof loadedFor === "string") load();
    },
    dispose() {
      disposed = true;
      generation++;
    },
    getState: () => state,
  };
}
