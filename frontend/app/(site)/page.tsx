import { Suspense } from "react";

import { SleepingCat } from "@/components/home/sleeping-cat";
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
    <section className="grid items-center gap-x-12 gap-y-10 pt-[clamp(1.5rem,1rem+6vh,5rem)] pb-[clamp(3rem,10vh,6rem)] lg:grid-cols-[minmax(0,1fr)_minmax(0,0.78fr)]">
      <div>
        <p className="m-0 mb-6 text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">Adopt from a shelter</p>
        <h1 className="m-0 max-w-[16ch] font-display text-[clamp(2.5rem,1.5rem+3.6vw,4.5rem)] leading-[1.08] font-extrabold tracking-[-0.03em]">
          Find the one who’s been{" "}
          <em className="rounded-control bg-coral px-[0.1em] not-italic [box-decoration-break:clone]">waiting</em> for
          you.
        </h1>
        <p className="mt-7 mb-0 max-w-[46ch] text-[clamp(1.0625rem,1rem+0.25vw,1.25rem)] leading-[1.45] text-ink-2">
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
      </div>
      <SleepingCat className="mx-auto w-full max-w-[20rem] sm:max-w-[24rem] lg:max-w-none" />
    </section>
  );
}
