import { SectionLabel } from "@/components/ui/states";
import { cx } from "@/lib/cx";

export type StatTone = "sage" | "yellow" | "sky" | "rose" | "sand";

export type Stat = { label: string; value: number; tone: StatTone; highlight?: boolean };

const ACCENT: Record<StatTone, string> = {
  sage: "border-sage",
  yellow: "border-yellow",
  sky: "border-sky",
  rose: "border-rose",
  sand: "border-sand-2",
};

export function StatGroup({ title, stats }: { title: string; stats: Stat[] }) {
  const id = `stats-${title.toLowerCase().replace(/\W+/g, "-")}`;
  return (
    <section aria-labelledby={id} className="grid content-start gap-3">
      <SectionLabel id={id}>{title}</SectionLabel>
      <dl className="m-0 grid grid-cols-[repeat(auto-fit,minmax(min(100%,9rem),1fr))] gap-2.5">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className={cx(
              "flex min-w-0 flex-col-reverse justify-end gap-1.5 rounded-control border-t-4 px-5 pt-3.5 pb-4",
              stat.highlight ? "border-ink bg-yellow" : cx("bg-paper", ACCENT[stat.tone]),
            )}
          >
            <dt className={cx("text-meta font-bold", stat.highlight ? "text-ink" : "text-ink-2")}>{stat.label}</dt>
            <dd className="m-0 font-display text-[clamp(2rem,1.6rem+1.2vw,2.75rem)] leading-none font-extrabold tracking-[-0.03em] tabular-nums">
              {stat.value}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
