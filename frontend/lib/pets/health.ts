import type { VaccinationRead } from "@/lib/api/types";

export function todayUtc(now: Date): string {
  return now.toISOString().slice(0, 10);
}

const vaccineKey = (name: string) => name.trim().toLowerCase();

export function overdueVaccinationIds(vaccinations: readonly VaccinationRead[], today: string): Set<string> {
  const latest = new Map<string, VaccinationRead>();
  for (const record of vaccinations) {
    const key = vaccineKey(record.vaccine_name);
    const current = latest.get(key);
    const newer =
      !current ||
      record.administered_on > current.administered_on ||
      (record.administered_on === current.administered_on && record.created_at > current.created_at);
    if (newer) latest.set(key, record);
  }
  const overdue = new Set<string>();
  for (const record of latest.values()) {
    if (record.next_due_on !== null && record.next_due_on < today) overdue.add(record.id);
  }
  return overdue;
}
