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
    <section aria-labelledby={id} className="grid content-start gap-4">
      <SectionLabel id={id}>{title}</SectionLabel>
      <dl
        className="m-0 grid gap-3 max-sm:gap-2"
        style={{
          gridTemplateColumns: `repeat(auto-fill, minmax(min(100%, max(8.5rem, calc((100% - ${stats.length - 1} * 0.75rem) / ${stats.length}))), 1fr))`,
        }}
      >
        {stats.map((stat) => (
          <div
            key={stat.label}
            className={cx(
              "flex min-w-0 flex-col-reverse justify-end gap-1 rounded-card border-t-4 px-4 pt-3 pb-3.5 max-sm:flex-row-reverse max-sm:items-baseline max-sm:gap-2.5 max-sm:border-t-0 max-sm:border-l-4 max-sm:py-2.5 max-sm:pl-3.5",
              stat.highlight ? "border-ink bg-yellow" : cx("bg-paper", ACCENT[stat.tone]),
            )}
          >
            <dt className={cx("text-meta font-bold", stat.highlight ? "text-ink" : "text-ink-2")}>{stat.label}</dt>
            <dd className="m-0 font-display text-[clamp(1.5rem,1.35rem+0.5vw,1.875rem)] leading-none max-sm:text-[1.375rem] font-extrabold tracking-[-0.03em] tabular-nums">
              {stat.value}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
