"use client";

const UPLOAD = "/image/upload/";

export function cloudinaryUrl(src: string, width: number): string {
  let url: URL;
  try {
    url = new URL(src);
  } catch {
    return src;
  }
  const at = url.pathname.indexOf(UPLOAD);
  if (url.protocol !== "https:" || url.hostname !== "res.cloudinary.com" || at === -1) return src;
  const before = url.pathname.slice(0, at + UPLOAD.length);
  const after = url.pathname.slice(at + UPLOAD.length);
  url.pathname = `${before}f_auto,q_auto,c_limit,w_${width}/${after}`;
  return url.toString();
}

export default function imageLoader({ src, width }: { src: string; width: number; quality?: number }): string {
  return cloudinaryUrl(src, width);
}
