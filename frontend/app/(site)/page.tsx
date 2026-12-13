import { Suspense } from "react";

import { ButtonLink } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/server";

async function AccountAction() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getClaims();
  return data?.claims ? (
    <ButtonLink href="/me" variant="secondary">
      My account
    </ButtonLink>
  ) : (
    <ButtonLink href="/signup" variant="secondary">
      Create an account
    </ButtonLink>
  );
}

export default function HomePage() {
  return (
    <section className="py-[clamp(1rem,2.5vw,2rem)]">
      <p className="m-0 mb-4 text-xs font-extrabold tracking-[0.08em] text-ink-3 uppercase">Adopt from a shelter</p>
      <h1 className="m-0 max-w-[14ch] font-display text-[clamp(44px,6.4vw,84px)] leading-[0.95] font-extrabold tracking-[-0.045em]">
        Find the one who’s been{" "}
        <em className="rounded-control bg-coral px-[0.1em] not-italic [box-decoration-break:clone]">waiting</em> for
        you.
      </h1>
      <p className="mt-6 mb-0 max-w-[46ch] text-xl leading-[1.45] text-ink-2">
        Browse pets from local shelters, read their health records in the open, and apply in a few minutes.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <ButtonLink href="/pets" variant="primary">
          Browse pets
        </ButtonLink>
        <Suspense>
          <AccountAction />
        </Suspense>
      </div>
    </section>
  );
}
