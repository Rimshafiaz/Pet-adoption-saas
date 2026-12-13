import { apiRequest } from "@/lib/api/request";
import type { OnboardingRequest, UserRead } from "@/lib/api/types";
import { createClient } from "@/lib/supabase/client";

type AuthedOptions = Omit<Parameters<typeof apiRequest>[1], "token">;

type TokenSource = () => Promise<string | undefined>;

export function createAuthedRequest(getToken: TokenSource) {
  return async function authedRequest<T>(path: string, options: AuthedOptions = {}): Promise<T> {
    return apiRequest<T>(path, { ...options, token: await getToken() });
  };
}

async function browserSessionToken(): Promise<string | undefined> {
  const { data } = await createClient().auth.getSession();
  return data.session?.access_token;
}

export const authedRequest = createAuthedRequest(browserSessionToken);

type AuthedRequest = ReturnType<typeof createAuthedRequest>;

export function createApi(request: AuthedRequest) {
  return {
    me: () => request<UserRead>("/me"),
    onboard: (body: OnboardingRequest) => request<UserRead>("/onboarding", { method: "POST", body }),
  };
}

export const api = createApi(authedRequest);
