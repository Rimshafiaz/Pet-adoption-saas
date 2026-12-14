import Link from "next/link";

import { StatusPill } from "@/components/ui/status-pill";
import { dueLabel, type AttentionItem } from "@/lib/shelter/dashboard";

const HEADING = "m-0 text-xs font-extrabold tracking-[0.08em] text-ink-3 uppercase";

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
    <section aria-labelledby="attention-title" className="grid gap-2.5">
      <h2 id="attention-title" className={HEADING}>
        Needs attention
      </h2>
      {items.length === 0 ? (
        <p className="m-0 rounded-control bg-sage/35 px-4 py-3 font-semibold">
          All caught up: no checkups due in the next 30 days and no overdue vaccinations.
        </p>
      ) : (
        <ul role="list" className="m-0 list-none border-b border-rule p-0">
          {items.map((item) => (
            <li key={item.key} className="border-t border-rule">
              <Link
                href={`/shelter/pets/${item.petId}#health`}
                className="group grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1.5 py-3 no-underline sm:grid-cols-[5.5rem_minmax(7rem,12rem)_minmax(0,1fr)_auto]"
              >
                <span className="col-span-2 sm:col-span-1">
                  {item.overdue ? (
                    <StatusPill status="overdue" />
                  ) : (
                    <span className="text-xs font-extrabold text-ink-2">Upcoming</span>
                  )}
                </span>
                <b className="min-w-0 font-display text-[17px] leading-tight font-extrabold [overflow-wrap:anywhere]">
                  {item.petName}
                </b>
                <span className="col-start-1 min-w-0 text-sm text-ink-2 sm:col-start-auto">
                  <span className="font-semibold text-ink">{item.what}</span> · {dueLabel(item.dueOn, today)}
                </span>
                <span className="col-start-2 row-start-2 justify-self-end text-[13px] font-extrabold underline decoration-2 underline-offset-[3px] group-hover:decoration-coral sm:col-start-auto sm:row-start-auto">
                  Open pet
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {truncated && (
        <p className="m-0 text-[13px] text-ink-2">
          Showing the most urgent 20 of each kind. Open Pets to see the rest.
        </p>
      )}
    </section>
  );
}
