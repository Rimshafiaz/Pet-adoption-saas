import type { ShelterDashboard } from "@/lib/api/types";
import { formatDate } from "@/lib/pets/format";

export type AttentionItem = {
  key: string;
  petId: string;
  petName: string;
  kind: "checkup" | "vaccination";
  what: string;
  dueOn: string;
  overdue: boolean;
};

const DAY_MS = 86_400_000;

export function daysBetween(fromIsoDate: string, toIsoDate: string): number {
  return Math.round((Date.parse(`${toIsoDate}T00:00:00Z`) - Date.parse(`${fromIsoDate}T00:00:00Z`)) / DAY_MS);
}

export function attentionItems(dashboard: ShelterDashboard, today: string): AttentionItem[] {
  const items: AttentionItem[] = [
    ...dashboard.upcoming_checkups.map((checkup) => ({
      key: `checkup-${checkup.pet_id}`,
      petId: checkup.pet_id,
      petName: checkup.pet_name,
      kind: "checkup" as const,
      what: "Checkup",
      dueOn: checkup.next_checkup_date,
      overdue: checkup.overdue || checkup.next_checkup_date < today,
    })),
    ...dashboard.overdue_vaccinations.map((vaccination) => ({
      key: `vaccination-${vaccination.pet_id}-${vaccination.vaccine_name}`,
      petId: vaccination.pet_id,
      petName: vaccination.pet_name,
      kind: "vaccination" as const,
      what: `${vaccination.vaccine_name} vaccination`,
      dueOn: vaccination.next_due_on,
      overdue: true,
    })),
  ];
  return items.sort(
    (a, b) =>
      Number(b.overdue) - Number(a.overdue) ||
      a.dueOn.localeCompare(b.dueOn) ||
      a.petName.localeCompare(b.petName) ||
      a.what.localeCompare(b.what),
  );
}

export function dueLabel(dueOn: string, today: string): string {
  const days = daysBetween(today, dueOn);
  if (days < 0) {
    const late = -days;
    return `Overdue by ${late} ${late === 1 ? "day" : "days"} · was due ${formatDate(dueOn)}`;
  }
  if (days === 0) return `Due today · ${formatDate(dueOn)}`;
  if (days === 1) return `Due tomorrow · ${formatDate(dueOn)}`;
  return `Due in ${days} days · ${formatDate(dueOn)}`;
}

export function petTotal(dashboard: ShelterDashboard): number {
  const { available, reserved, adopted, archived } = dashboard.pets;
  return available + reserved + adopted + archived;
}

export function inCare(dashboard: ShelterDashboard): number {
  return dashboard.pets.available + dashboard.pets.reserved;
}
