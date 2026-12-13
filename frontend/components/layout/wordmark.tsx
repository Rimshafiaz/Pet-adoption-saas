import Link from "next/link";

import { cx } from "@/lib/cx";

export function Wordmark({ className }: { className?: string }) {
  return (
    <Link
      href="/"
      className={cx(
        "inline-flex items-baseline font-display text-[26px] leading-none font-extrabold tracking-[-0.04em] no-underline after:ml-[3px] after:size-[9px] after:rounded-full after:bg-coral after:content-['']",
        className,
      )}
    >
      homeward
    </Link>
  );
}
