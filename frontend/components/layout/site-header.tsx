import { Suspense } from "react";

import { createClient } from "@/lib/supabase/server";

import { HEADER_ALERTS_ID, HeaderNav } from "./header-nav";
import { Wordmark } from "./wordmark";

async function SignedInNav() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getClaims();
  return <HeaderNav signedIn={Boolean(data?.claims)} />;
}

export function SiteHeader() {
  return (
    <header className="bg-yellow">
      <div className="relative mx-auto flex min-h-[68px] max-w-page items-center gap-6 px-gutter">
        <Wordmark />
        <Suspense
          fallback={
            <Suspense>
              <HeaderNav signedIn={null} />
            </Suspense>
          }
        >
          <SignedInNav />
        </Suspense>
      </div>
      <div id={HEADER_ALERTS_ID} />
    </header>
  );
}
