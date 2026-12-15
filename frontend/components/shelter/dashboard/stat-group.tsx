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
      <dl className="m-0 grid grid-cols-[repeat(auto-fill,minmax(min(100%,max(11rem,calc((100%-3*1rem)/4))),1fr))] gap-4">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className={cx(
              "flex min-h-[clamp(7rem,6rem+2vw,8.5rem)] min-w-0 flex-col-reverse justify-end gap-2 rounded-card border-t-4 px-[clamp(1.25rem,1rem+0.75vw,1.75rem)] pt-5 pb-6",
              stat.highlight ? "border-ink bg-yellow" : cx("bg-paper", ACCENT[stat.tone]),
            )}
          >
            <dt className={cx("text-lead font-bold", stat.highlight ? "text-ink" : "text-ink-2")}>{stat.label}</dt>
            <dd className="m-0 font-display text-[clamp(2.25rem,1.8rem+1.4vw,3.25rem)] leading-none font-extrabold tracking-[-0.03em] tabular-nums">
              {stat.value}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
