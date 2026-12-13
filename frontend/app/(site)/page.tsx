import { ButtonLink } from "@/components/ui/button";

export default function HomePage() {
  return (
    <section className="py-4 sm:py-8">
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
        <ButtonLink href="/login" variant="secondary">
          Log in
        </ButtonLink>
      </div>
    </section>
  );
}
