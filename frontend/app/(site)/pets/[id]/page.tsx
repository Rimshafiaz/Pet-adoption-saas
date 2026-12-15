import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { AdopterPanel } from "@/components/adopter/adopter-panel";
import { HealthSection } from "@/components/pets/health-section";
import { petPhotoAlt } from "@/components/pets/pet-card";
import { PetGallery } from "@/components/pets/pet-gallery";
import { PetDetailSkeleton } from "@/components/pets/skeletons";
import { StatusPill } from "@/components/ui/status-pill";
import { AccountProvider } from "@/lib/account/account-context";
import { getPet } from "@/lib/pets/api";
import { listedLabel, longAge, sexLabel, sizeLabel, speciesLabel } from "@/lib/pets/format";
import { todayUtc } from "@/lib/pets/health";
import { backHref } from "@/lib/pets/links";

export async function generateMetadata({ params }: PageProps<"/pets/[id]">): Promise<Metadata> {
  const pet = await getPet((await params).id);
  return { title: pet ? pet.name : "Pet not found" };
}

function Text({ title, children }: { title: string; children: string }) {
  return (
    <div>
      <h2 className="m-0 mb-2 font-display text-xl leading-tight font-extrabold tracking-[-0.02em]">{title}</h2>
      <p className="m-0 whitespace-pre-line [overflow-wrap:anywhere]">{children}</p>
    </div>
  );
}

async function PetDetailView({ params, searchParams }: PageProps<"/pets/[id]">) {
  const pet = await getPet((await params).id);
  if (!pet) notFound();
  const back = backHref((await searchParams).from);
  const now = new Date();
  const facts: [string, string][] = [
    ["Species", speciesLabel(pet.species)],
    ["Breed", pet.breed?.trim() || "Not recorded"],
    ["Age", longAge(pet.age_months)],
    ["Sex", pet.sex === "unknown" ? "Unknown" : sexLabel(pet.sex)],
    ["Size", pet.size === "unknown" ? "Unknown" : sizeLabel(pet.size)],
    ["Listed", listedLabel(pet.created_at, now).replace(/^Listed /, "")],
  ];
  return (
    <div className="grid gap-[clamp(1.5rem,1rem+2vw,2.5rem)]">
      <p className="m-0 -mt-2 -mb-4">
        <Link
          href={back}
          className="inline-flex min-h-11 items-center gap-2 rounded-full bg-sand px-5 text-base font-extrabold no-underline shadow-lip hover:bg-sand-2"
        >
          ← All pets
        </Link>
      </p>
      <div className="grid items-start gap-[clamp(1.5rem,1rem+2vw,2.5rem)] min-[56rem]:grid-cols-[minmax(0,min(36rem,45%))_minmax(0,1fr)]">
        <PetGallery photos={pet.photos} name={pet.name} alt={petPhotoAlt(pet)} species={pet.species} />
        <div className="grid min-w-0 gap-5">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <h1 className="m-0 min-w-0 font-display text-[clamp(2.5rem,1.6rem+3.5vw,4rem)] leading-[0.95] font-extrabold tracking-[-0.04em] [overflow-wrap:anywhere]">
              {pet.name}
            </h1>
            <StatusPill status={pet.status} />
          </div>
          <dl className="m-0 grid grid-cols-[repeat(auto-fill,minmax(min(100%,9rem),1fr))] gap-x-4 gap-y-3 rounded-card bg-paper p-4">
            {facts.map(([term, value]) => (
              <div key={term} className="min-w-0">
                <dt className="text-xs font-extrabold tracking-[0.09em] text-ink-2 uppercase">{term}</dt>
                <dd className="m-0 font-bold [overflow-wrap:anywhere]">{value}</dd>
              </div>
            ))}
          </dl>
          <AccountProvider>
            <AdopterPanel petId={pet.id} petName={pet.name} petStatus={pet.status} />
          </AccountProvider>
          {pet.description?.trim() && <Text title={`About ${pet.name}`}>{pet.description.trim()}</Text>}
          {pet.temperament?.trim() && <Text title="Temperament">{pet.temperament.trim()}</Text>}
        </div>
      </div>
      <HealthSection pet={pet} today={todayUtc(now)} />
    </div>
  );
}

export default function PetDetailPage(props: PageProps<"/pets/[id]">) {
  return (
    <Suspense fallback={<PetDetailSkeleton />}>
      <PetDetailView {...props} />
    </Suspense>
  );
}
