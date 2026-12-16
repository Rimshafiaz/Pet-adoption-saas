import Link from "next/link";

import { SiteHeader } from "@/components/layout/site-header";
import { SkipLink } from "@/components/layout/skip-link";

export default function SiteLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <SkipLink />
      <SiteHeader />
      <main id="main" className="page-container flex-1 py-[clamp(2rem,1rem+5vw,3rem)]">
        {children}
      </main>
      <footer className="page-container border-t border-rule py-5 text-small text-ink-2">
        <Link href="/credits" className="text-ink-2 underline hover:text-ink">
          Photo credits
        </Link>
      </footer>
    </>
  );
}
