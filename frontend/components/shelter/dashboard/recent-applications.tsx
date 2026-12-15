import Link from "next/link";

import { StatusPill } from "@/components/ui/status-pill";
import type { ShelterAdoptionApplicationRead } from "@/lib/api/types";
import { formatDate } from "@/lib/pets/format";
import { applicationsHref } from "@/lib/shelter/applications";

export function RecentApplications({ applications }: { applications: ShelterAdoptionApplicationRead[] }) {
  return (
    <section aria-labelledby="recent-title" className="grid gap-2.5">
      <h2 id="recent-title" className="m-0 text-xs font-extrabold tracking-[0.08em] text-ink-3 uppercase">
        Recent applications
      </h2>
      {applications.length === 0 ? (
        <p className="m-0 rounded-control bg-paper px-4 py-3 text-ink-2">No applications yet.</p>
      ) : (
        <ul role="list" className="m-0 list-none divide-y divide-rule rounded-card bg-paper px-4 py-0">
          {applications.map((application) => (
            <li
              key={application.id}
              className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1.5 py-3 sm:grid-cols-[5.5rem_minmax(0,1fr)_auto]"
            >
              <span className="col-span-2 sm:col-span-1">
                <StatusPill status={application.status} />
              </span>
              <div className="min-w-0">
                <p className="m-0 font-display text-[17px] leading-tight font-extrabold [overflow-wrap:anywhere]">
                  {application.pet.name}
                </p>
                <p className="m-0 text-sm text-ink-2 [overflow-wrap:anywhere]">
                  {application.applicant.display_name} · applied {formatDate(application.created_at)}
                </p>
              </div>
              <Link
                href={applicationsHref({ pet: application.pet.id })}
                aria-label={`Review applications for ${application.pet.name}`}
                className="inline-flex min-h-11 items-center text-[13px] font-extrabold underline decoration-2 underline-offset-[3px] hover:decoration-coral nav:min-h-0"
              >
                Review
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
