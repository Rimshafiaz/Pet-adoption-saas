import { apiRequest } from "@/lib/api/request";
import type { UserProfile } from "@/lib/api/types";
import { createClient } from "@/lib/supabase/client";

type AuthedOptions = Omit<Parameters<typeof apiRequest>[1], "token">;

export async function authedRequest<T>(path: string, options: AuthedOptions = {}): Promise<T> {
  const { data } = await createClient().auth.getSession();
  return apiRequest<T>(path, { ...options, token: data.session?.access_token });
}

export const api = {
  me: () => authedRequest<UserProfile>("/me"),
};
