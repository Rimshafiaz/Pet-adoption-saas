"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { Count } from "@/components/ui/count";

import { Wordmark } from "./wordmark";

export type ShelterNavItem = { href: string; label: string; exact?: boolean; count?: number; countLabel?: string };

export function ShelterShell({
  organisation,
  detail,
  items,
  footer,
  children,
}: {
  organisation: string;
  detail?: string;
  items: ShelterNavItem[];
  footer?: ReactNode;
  children: ReactNode;
}) {
  const pathname = usePathname();
  return (
    <div className="grid min-h-dvh grid-cols-[minmax(0,1fr)] grid-rows-[auto_1fr] nav:grid-cols-[224px_minmax(0,1fr)] nav:grid-rows-none">
      <aside className="flex min-w-0 flex-wrap items-center gap-3 bg-sand p-3 nav:flex-col nav:flex-nowrap nav:items-stretch nav:gap-6 nav:px-3 nav:py-6">
        <Wordmark className="pl-2 text-[22px]" />
        <p className="m-0 hidden pl-2 text-[13px] leading-[1.3] text-ink-2 nav:block">
          <strong className="block font-display text-[15px] leading-[1.2] font-bold text-ink">{organisation}</strong>
          {detail}
        </p>
        <nav aria-label="Shelter" className="order-last w-full min-w-0 nav:order-none nav:w-auto">
          <ul className="m-0 flex list-none gap-0.5 overflow-x-auto p-0 nav:grid">
            {items.map((item) => {
              const current = pathname === item.href || (!item.exact && pathname.startsWith(`${item.href}/`));
              return (
                <li key={item.href} className="shrink-0">
                  <Link
                    href={item.href}
                    aria-current={current ? "page" : undefined}
                    className="flex items-center justify-between gap-3 rounded-control px-2.5 py-[9px] max-nav:min-h-11 font-bold whitespace-nowrap no-underline hover:bg-sand-2 aria-[current=page]:bg-ink aria-[current=page]:text-yellow"
                  >
                    {item.label}
                    {item.count !== undefined && (
                      <Count value={item.count} label={item.countLabel ?? `${item.count}`} tone="yellow" />
                    )}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
        {footer && <div className="ml-auto nav:mt-auto nav:ml-0 nav:pl-1">{footer}</div>}
      </aside>
      <main id="main" className="min-w-0 bg-paper px-[clamp(1rem,3vw,2rem)] py-[clamp(1rem,2vw,1.5rem)]">
        <div className="max-w-page">{children}</div>
      </main>
    </div>
  );
}
