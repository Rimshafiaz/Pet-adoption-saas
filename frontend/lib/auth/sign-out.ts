type SignOutScope = "global" | "local";

export type SignOutClient = {
  signOut(options?: { scope?: SignOutScope }): Promise<{ error: unknown }>;
  getSession(): Promise<{ data: { session: unknown } }>;
};

export class SignOutError extends Error {
  constructor(public readonly causes: unknown[]) {
    super("We couldn’t log you out. You’re still signed in on this device.");
    this.name = "SignOutError";
  }
}

async function attempt(run: () => Promise<{ error: unknown }>): Promise<unknown> {
  try {
    const { error } = await run();
    return error ?? null;
  } catch (error) {
    return error ?? new Error("Sign-out failed");
  }
}

async function sessionRemains(auth: SignOutClient): Promise<boolean> {
  try {
    const { data } = await auth.getSession();
    return data.session !== null && data.session !== undefined;
  } catch {
    return true;
  }
}

export async function signOut(auth: SignOutClient): Promise<SignOutScope> {
  const globalError = await attempt(() => auth.signOut());
  if (!(await sessionRemains(auth))) return globalError ? "local" : "global";

  const localError = await attempt(() => auth.signOut({ scope: "local" }));
  if (!(await sessionRemains(auth))) return "local";

  throw new SignOutError([globalError, localError].filter(Boolean));
}

export function reloadAt(path: string) {
  window.location.assign(path);
}
