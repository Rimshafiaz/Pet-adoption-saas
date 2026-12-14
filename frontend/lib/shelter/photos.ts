import { ApiError } from "@/lib/api/request";

export const MAX_PHOTOS = 10;
export const MAX_PHOTO_BYTES = 5 * 1024 * 1024;
export const PHOTO_TYPES = ["image/jpeg", "image/png", "image/webp"] as const;

export function photoFileProblem(file: Pick<File, "size" | "type">): string | null {
  if (!(PHOTO_TYPES as readonly string[]).includes(file.type)) return "Choose a JPEG, PNG or WebP image.";
  if (file.size === 0) return "That file is empty.";
  if (file.size > MAX_PHOTO_BYTES) return "Photos must be 5 MB or smaller.";
  return null;
}

export function photoErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) return "Something went wrong. Try again.";
  switch (error.status) {
    case 0:
      return "Couldn’t reach the server. Check your connection and try again.";
    case 413:
      return "Photos must be 5 MB or smaller.";
    case 415:
      return "That file isn’t a JPEG, PNG or WebP image.";
    case 502:
      return "The photo service didn’t respond. Try again in a moment.";
    case 503:
      return "Photo uploads aren’t available right now.";
    default:
      return error.message;
  }
}
