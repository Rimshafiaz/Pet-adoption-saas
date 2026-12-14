"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { useAccount } from "@/lib/account/account-context";
import { cx } from "@/lib/cx";

export const ADOPTER_TABS = [
  { href: "/me/applications", label: "Applications" },
  { href: "/me/favourites", label: "Favourites" },
  { href: "/me/adopted", label: "Adopted pets" },
  { href: "/me", label: "Account" },
] as const;

export function AdopterTabs() {
  const { state } = useAccount();
  const pathname = usePathname();
  if (state.status !== "ready" || state.user.role !== "adopter") return null;
  return (
    <nav aria-label="Your adoption" className="mb-6">
      <ul role="list" className="m-0 flex list-none flex-wrap gap-2 p-0">
        {ADOPTER_TABS.map((tab) => {
          const current = pathname === tab.href;
          return (
            <li key={tab.href}>
              <Link
                href={tab.href}
                aria-current={current ? "page" : undefined}
                className={cx(
                  "inline-flex min-h-11 items-center rounded-full px-4 text-sm font-extrabold no-underline focus-visible:shadow-focus-ring focus-visible:outline-none",
                  current ? "bg-ink text-yellow" : "bg-paper text-ink hover:bg-yellow-tint",
                )}
              >
                {tab.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
