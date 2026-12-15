import { ButtonLink } from "@/components/ui/button";

export default function PetNotFound() {
  return (
    <>
      <p className="m-0 mb-3 text-label font-extrabold tracking-[0.08em] text-ink-3 uppercase">Error 404</p>
      <h1 className="m-0 max-w-[16ch] font-display text-[clamp(40px,6vw,64px)] leading-[0.98] font-extrabold tracking-[-0.04em]">
        We couldn’t find that pet.
      </h1>
      <p className="mt-5 max-w-[46ch] text-lg text-ink-2">The link may be wrong, or the pet is no longer listed.</p>
      <div className="mt-6 flex flex-wrap gap-3">
        <ButtonLink href="/pets" variant="primary">
          Browse pets
        </ButtonLink>
      </div>
    </>
  );
}
