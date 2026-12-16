import Link from "next/link";

import { cx } from "@/lib/cx";

export function Wordmark({ className }: { className?: string }) {
  return (
    <Link
      href="/"
      className={cx(
        "-my-3 inline-flex items-baseline py-3 font-display text-[26px] leading-none max-nav:text-[22px] max-nav:after:size-2 font-extrabold tracking-[-0.04em] no-underline after:ml-[3px] after:size-[9px] after:rounded-full after:bg-coral after:content-['']",
        className,
      )}
    >
      Pet Adoption
    </Link>
  );
}
