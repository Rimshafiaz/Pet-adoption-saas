import { ApiError } from "@/lib/api/request";

export const ONBOARDING_REQUIRED = "Onboarding required";

export function isUnauthenticated(error: unknown): error is ApiError {
  return error instanceof ApiError && error.status === 401;
}

export function needsOnboarding(error: unknown): error is ApiError {
  return error instanceof ApiError && error.status === 403 && error.detail === ONBOARDING_REQUIRED;
}
