import assert from "node:assert/strict";
import { test } from "node:test";

import type { VaccinationRead } from "@/lib/api/types";
import { overdueVaccinationIds, todayUtc } from "@/lib/pets/health";

function shot(
  id: string,
  name: string,
  given: string,
  due: string | null,
  created = `${given}T09:00:00Z`,
): VaccinationRead {
  return {
    id,
    vaccine_name: name,
    administered_on: given,
    next_due_on: due,
    administered_by: null,
    created_at: created,
  };
}

test("today is the UTC calendar date", () => {
  assert.equal(todayUtc(new Date("2026-12-14T23:30:00-05:00")), "2026-12-15");
});

test("due yesterday is overdue; due today or later and no due date are not", () => {
  const today = "2026-12-14";
  const records = [
    shot("a", "Rabies", "2025-12-01", "2026-12-13"),
    shot("b", "Distemper", "2025-12-01", "2026-12-14"),
    shot("c", "Lepto", "2025-12-01", null),
  ];
  assert.deepEqual([...overdueVaccinationIds(records, today)], ["a"]);
});

test("only the latest record per vaccine counts, matched case- and space-insensitively", () => {
  const records = [
    shot("old", "Rabies", "2024-01-01", "2025-01-01"),
    shot("new", " rabies ", "2026-06-01", "2027-06-01"),
  ];
  assert.equal(overdueVaccinationIds(records, "2026-12-14").size, 0);
  const lapsed = [shot("old", "FVRCP", "2024-01-01", "2025-01-01"), shot("older", "fvrcp", "2023-01-01", "2024-01-01")];
  assert.deepEqual([...overdueVaccinationIds(lapsed, "2026-12-14")], ["old"]);
});

test("same-day records are resolved by creation time", () => {
  const records = [
    shot("first", "Rabies", "2025-01-01", "2026-01-01", "2025-01-01T08:00:00Z"),
    shot("second", "Rabies", "2025-01-01", "2028-01-01", "2025-01-01T10:00:00Z"),
  ];
  assert.equal(overdueVaccinationIds(records, "2026-12-14").size, 0);
});
