import { cx } from "@/lib/cx";

export function Count({ value, label, tone = "coral" }: { value: number; label: string; tone?: "coral" | "yellow" }) {
  return (
    <span
      className={cx(
        "inline-grid h-[22px] min-w-[22px] place-items-center rounded-full px-[7px] text-label leading-none font-extrabold text-ink",
        tone === "coral" ? "bg-coral" : "bg-yellow",
      )}
    >
      <span aria-hidden="true">{value}</span>
      <span className="sr-only">{label}</span>
    </span>
  );
}
