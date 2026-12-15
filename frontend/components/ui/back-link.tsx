import Link from "next/link";
import type { ReactNode } from "react";

export function BackLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link
      href={href}
      className="inline-flex min-h-11 items-center gap-2 rounded-full bg-sand px-5 text-base font-extrabold no-underline shadow-lip hover:bg-sand-2"
    >
      ← {children}
    </Link>
  );
}
