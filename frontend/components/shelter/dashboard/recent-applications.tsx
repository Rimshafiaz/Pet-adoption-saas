import Link from "next/link";

import { SectionLabel } from "@/components/ui/states";
import { StatusPill } from "@/components/ui/status-pill";
import type { ShelterAdoptionApplicationRead } from "@/lib/api/types";
import { formatDate } from "@/lib/pets/format";
import { applicationsHref } from "@/lib/shelter/applications";

export function RecentApplications({ applications }: { applications: ShelterAdoptionApplicationRead[] }) {
  return (
    <section aria-labelledby="recent-title" className="grid content-start gap-3">
      <SectionLabel id="recent-title">Recent applications</SectionLabel>
      {applications.length === 0 ? (
        <p className="m-0 rounded-card bg-paper px-5 py-4 text-lead text-ink-2">No applications yet.</p>
      ) : (
        <ul role="list" className="m-0 list-none divide-y divide-rule rounded-card bg-paper px-5 py-0">
          {applications.map((application) => (
            <li
              key={application.id}
              className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1.5 py-3.5 sm:grid-cols-[5.5rem_minmax(0,1fr)_auto]"
            >
              <span className="col-span-2 sm:col-span-1">
                <StatusPill status={application.status} />
              </span>
              <div className="min-w-0">
                <p className="m-0 font-display text-item font-extrabold break-words">
                  {application.pet.name}
                </p>
                <p className="m-0 text-meta text-ink-2 [overflow-wrap:anywhere]">
                  {application.applicant.display_name} · applied {formatDate(application.created_at)}
                </p>
              </div>
              <Link
                href={applicationsHref({ pet: application.pet.id })}
                aria-label={`Review applications for ${application.pet.name}`}
                className="inline-flex min-h-11 items-center text-small font-extrabold underline decoration-2 underline-offset-[3px] hover:decoration-coral nav:min-h-0"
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
