import { Suspense } from "react";

import { createClient } from "@/lib/supabase/server";

import { SiteNav } from "./account-chrome";
import { HeaderBar } from "./header-bar";

async function SignedInNav() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getClaims();
  return <SiteNav signedIn={Boolean(data?.claims)} />;
}

export function SiteHeader() {
  return (
    <HeaderBar>
      <Suspense
        fallback={
          <Suspense>
            <SiteNav signedIn={null} />
          </Suspense>
        }
      >
        <SignedInNav />
      </Suspense>
    </HeaderBar>
  );
}
