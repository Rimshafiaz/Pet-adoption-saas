import type { ReactNode } from "react";

import { mapsUrl, telHref } from "@/lib/account/shelter-profile";
import type { PublicShelterRead } from "@/lib/api/types";

const LINK = "font-semibold text-ink underline decoration-rule-strong underline-offset-3 hover:decoration-ink [overflow-wrap:anywhere]";

export function ShelterContact({ shelter, petName }: { shelter: PublicShelterRead; petName: string }) {
  const rows: [string, ReactNode][] = [["City", shelter.city]];
  if (shelter.address) {
    rows.push([
      "Address",
      <>
        <span className="block">{shelter.address}</span>
        <a href={mapsUrl(shelter.address, shelter.city)} target="_blank" rel="noopener noreferrer" className={`${LINK} text-meta`}>
          Open in Maps<span className="sr-only"> (opens in a new tab)</span>
        </a>
      </>,
    ]);
  }
  if (shelter.phone) {
    rows.push([
      "Phone",
      <a key="phone" href={telHref(shelter.phone)} className={LINK}>
        {shelter.phone}
      </a>,
    ]);
  }
  if (shelter.contact_email) {
    rows.push([
      "Email",
      <a key="email" href={`mailto:${shelter.contact_email}`} className={LINK}>
        {shelter.contact_email}
      </a>,
    ]);
  }

  return (
    <section
      aria-labelledby="shelter-title"
      className="grid gap-4 rounded-card border-t-4 border-sky bg-paper p-[clamp(1rem,0.6rem+1.5vw,1.5rem)]"
    >
      <div className="grid gap-1">
        <p className="m-0 text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">Provided by</p>
        <h2 id="shelter-title" className="m-0 font-display text-section font-extrabold tracking-[-0.03em] break-words">
          {shelter.name}
        </h2>
        {shelter.description?.trim() && <p className="m-0 mt-1 max-w-[65ch] text-ink-2">{shelter.description.trim()}</p>}
      </div>
      <dl className="m-0 grid grid-cols-[repeat(auto-fit,minmax(min(100%,13rem),1fr))] gap-3">
        {rows.map(([term, value]) => (
          <div key={term} className="min-w-0 rounded-control bg-sand px-4 py-3">
            <dt className="text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">{term}</dt>
            <dd className="m-0 mt-1 text-lead font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="m-0 text-small text-ink-2">
        Questions about {petName}? Contact the shelter directly. Applications are made through Pet Adoption.
      </p>
    </section>
  );
}
