import type { ApplicationStatus, PetStatus } from "@/lib/api/types";
import { cx } from "@/lib/cx";

export type PillStatus = PetStatus | ApplicationStatus | "overdue";

const LABELS: Record<PillStatus, string> = {
  available: "Available",
  reserved: "Reserved",
  adopted: "Adopted",
  archived: "Archived",
  pending: "Pending",
  approved: "Approved",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
  overdue: "Overdue",
};

const FILLED: Record<PillStatus, { bg: string; dot: string; text?: string }> = {
  available: { bg: "bg-sage", dot: "before:bg-ink" },
  approved: { bg: "bg-sage", dot: "before:bg-ink" },
  reserved: { bg: "bg-yellow", dot: "before:bg-ink" },
  pending: { bg: "bg-yellow", dot: "before:bg-ink" },
  adopted: { bg: "bg-sky", dot: "before:bg-ink" },
  rejected: { bg: "bg-rose", dot: "before:bg-red" },
  overdue: { bg: "bg-rose", dot: "before:bg-red" },
  archived: { bg: "bg-sand", dot: "before:bg-ink-3", text: "text-ink-2" },
  withdrawn: { bg: "bg-sand", dot: "before:bg-ink-3", text: "text-ink-2" },
};

const ON_PLATE_DOTS: Partial<Record<PillStatus, string>> = {
  available: "before:bg-sage-ink",
  approved: "before:bg-sage-ink",
  reserved: "before:bg-[#c79300]",
  adopted: "before:bg-sky-ink",
};

export function statusLabel(status: PillStatus): string {
  return LABELS[status];
}

export function StatusPill({ status, onPlate = false }: { status: PillStatus; onPlate?: boolean }) {
  const filled = FILLED[status];
  return (
    <span
      data-status={status}
      className={cx(
        "inline-flex h-6 items-center gap-1.5 rounded-full pr-2.5 pl-2 text-xs leading-none font-extrabold tracking-[0.01em] whitespace-nowrap",
        "before:size-[7px] before:rounded-full before:content-['']",
        onPlate ? "bg-paper" : filled.bg,
        (onPlate && ON_PLATE_DOTS[status]) || filled.dot,
        filled.text ?? "text-ink",
      )}
    >
      {LABELS[status]}
    </span>
  );
}
