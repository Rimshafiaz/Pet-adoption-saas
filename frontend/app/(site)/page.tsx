import { Suspense } from "react";

import { ButtonLink } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/server";

async function AccountAction() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getClaims();
  return data?.claims ? (
    <ButtonLink href="/me" variant="secondary" size="lg">
      My account
    </ButtonLink>
  ) : (
    <ButtonLink href="/signup" variant="secondary" size="lg">
      Create an account
    </ButtonLink>
  );
}

export default function HomePage() {
  return (
    <section className="flex min-h-[min(48rem,calc(100dvh-68px-2*clamp(2rem,1rem+5vw,3rem)))] flex-col justify-center pt-[clamp(1rem,2.5vw,2rem)] pb-[clamp(2rem,8vh,6rem)]">
      <p className="m-0 mb-5 text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">Adopt from a shelter</p>
      <h1 className="m-0 max-w-[14ch] font-display text-[clamp(44px,1.6rem+5.2vw,104px)] leading-[0.95] font-extrabold tracking-[-0.045em]">
        Find the one who’s been{" "}
        <em className="rounded-control bg-coral px-[0.1em] not-italic [box-decoration-break:clone]">waiting</em> for
        you.
      </h1>
      <p className="mt-7 mb-0 max-w-[46ch] text-[clamp(1.125rem,1rem+0.45vw,1.5rem)] leading-[1.45] text-ink-2">
        Browse pets from local shelters, read their health records in the open, and apply in a few minutes.
      </p>
      <div className="mt-9 flex flex-wrap gap-3">
        <ButtonLink href="/pets" variant="primary" size="lg">
          Browse pets
        </ButtonLink>
        <Suspense>
          <AccountAction />
        </Suspense>
      </div>
    </section>
  );
}
