import { cx } from "@/lib/cx";

export type Stat = { label: string; value: number; highlight?: boolean };

export function StatGroup({ title, stats }: { title: string; stats: Stat[] }) {
  const id = `stats-${title.toLowerCase().replace(/\W+/g, "-")}`;
  return (
    <section aria-labelledby={id} className="grid gap-2.5">
      <h2 id={id} className="m-0 text-xs font-extrabold tracking-[0.08em] text-ink-3 uppercase">
        {title}
      </h2>
      <dl className="m-0 grid grid-cols-[repeat(auto-fit,minmax(min(100%,8.5rem),1fr))] gap-2">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className={cx(
              "flex min-w-0 flex-col-reverse justify-end gap-1 rounded-control px-4 py-3",
              stat.highlight ? "bg-yellow" : "bg-cream",
            )}
          >
            <dt className={cx("text-[13px] leading-tight font-semibold", stat.highlight ? "text-ink" : "text-ink-2")}>
              {stat.label}
            </dt>
            <dd className="m-0 font-display text-[clamp(1.75rem,1.4rem+1.2vw,2.25rem)] leading-none font-extrabold tracking-[-0.03em] tabular-nums">
              {stat.value}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
