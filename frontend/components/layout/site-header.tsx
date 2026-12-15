import { Suspense } from "react";

import { createClient } from "@/lib/supabase/server";

import { HeaderBar } from "./header-bar";
import { HeaderNav } from "./header-nav";

async function SignedInNav() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getClaims();
  return <HeaderNav signedIn={Boolean(data?.claims)} />;
}

export function SiteHeader() {
  return (
    <HeaderBar>
      <Suspense
        fallback={
          <Suspense>
            <HeaderNav signedIn={null} />
          </Suspense>
        }
      >
        <SignedInNav />
      </Suspense>
    </HeaderBar>
  );
}
