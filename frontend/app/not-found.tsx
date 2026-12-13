import type { Metadata } from "next";

import { SiteHeader } from "@/components/layout/site-header";
import { ButtonLink } from "@/components/ui/button";

export const metadata: Metadata = { title: "Page not found" };

export default function NotFound() {
  return (
    <>
      <SiteHeader />
      <main id="main" className="mx-auto w-full max-w-page flex-1 px-gutter py-[clamp(2rem,1rem+5vw,3rem)]">
        <p className="m-0 mb-3 text-xs font-extrabold tracking-[0.08em] text-ink-3 uppercase">Error 404</p>
        <h1 className="m-0 max-w-[16ch] font-display text-[clamp(40px,6vw,64px)] leading-[0.98] font-extrabold tracking-[-0.04em]">
          This page has wandered off.
        </h1>
        <p className="mt-5 max-w-[46ch] text-lg text-ink-2">
          The link may be old, or the page may not exist yet.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <ButtonLink href="/" variant="primary">
            Go to the home page
          </ButtonLink>
        </div>
      </main>
    </>
  );
}
