const DEFAULT_NEXT = "/me";
const BASE = "http://localhost";

export function safeNext(value: unknown, fallback = DEFAULT_NEXT): string {
  if (typeof value !== "string" || !value.startsWith("/") || /[\u0000-\u001f\u007f\\]/.test(value)) {
    return fallback;
  }
  let url: URL;
  try {
    url = new URL(value, BASE);
  } catch {
    return fallback;
  }
  if (url.origin !== BASE || !url.pathname.startsWith("/") || url.pathname.startsWith("//")) {
    return fallback;
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

export function loginHref(returnTo: string): string {
  return `/login?next=${encodeURIComponent(safeNext(returnTo))}`;
}
