import Link from "next/link";

import { SectionLabel } from "@/components/ui/states";
import { StatusPill } from "@/components/ui/status-pill";
import { dueLabel, type AttentionItem } from "@/lib/shelter/dashboard";

export function AttentionList({
  items,
  today,
  truncated,
}: {
  items: AttentionItem[];
  today: string;
  truncated: boolean;
}) {
  return (
    <section aria-labelledby="attention-title" className="grid content-start gap-3">
      <SectionLabel id="attention-title">Needs attention</SectionLabel>
      {items.length === 0 ? (
        <p className="m-0 rounded-card bg-sage/35 px-5 py-4 text-lead font-semibold">
          All caught up: no checkups due in the next 30 days and no overdue vaccinations.
        </p>
      ) : (
        <ul role="list" className="m-0 list-none divide-y divide-rule rounded-card bg-paper px-5 py-0">
          {items.map((item) => (
            <li key={item.key}>
              <Link
                href={`/shelter/pets/${item.petId}#health`}
                className="group grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1.5 py-3.5 no-underline sm:grid-cols-[5.5rem_minmax(7rem,12rem)_minmax(0,1fr)_auto]"
              >
                <span className="col-span-2 sm:col-span-1">
                  {item.overdue ? (
                    <StatusPill status="overdue" />
                  ) : (
                    <span className="text-label font-extrabold text-ink-2">Upcoming</span>
                  )}
                </span>
                <b className="min-w-0 font-display text-item font-extrabold break-words">
                  {item.petName}
                </b>
                <span className="col-start-1 min-w-0 text-meta text-ink-2 sm:col-start-auto">
                  <span className="font-semibold text-ink">{item.what}</span> · {dueLabel(item.dueOn, today)}
                </span>
                <span className="col-start-2 row-start-2 justify-self-end text-small font-extrabold underline decoration-2 underline-offset-[3px] group-hover:decoration-coral sm:col-start-auto sm:row-start-auto">
                  Open pet
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {truncated && (
        <p className="m-0 text-small text-ink-2">
          Showing the most urgent 20 of each kind. Open Pets to see the rest.
        </p>
      )}
    </section>
  );
}
