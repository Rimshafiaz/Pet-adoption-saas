import assert from "node:assert/strict";
import { test } from "node:test";

import type { ShelterDashboard } from "@/lib/api/types";
import { attentionItems, daysBetween, dueLabel, inCare, petTotal } from "@/lib/shelter/dashboard";

export function dashboard(overrides: Partial<ShelterDashboard> = {}): ShelterDashboard {
  return {
    pets: { available: 3, reserved: 1, adopted: 2, archived: 1 },
    applications: { pending: 2, approved: 1, adopted: 2, rejected: 1, withdrawn: 0 },
    recent_applications: [],
    upcoming_checkups: [],
    overdue_vaccinations: [],
    ...overrides,
  };
}

const checkup = (pet: string, next: string, overdue = false) => ({
  pet_id: `id-${pet}`,
  pet_name: pet,
  pet_status: "available" as const,
  last_checkup_date: "2026-06-01",
  next_checkup_date: next,
  overdue,
});

const vaccination = (pet: string, vaccine: string, due: string) => ({
  pet_id: `id-${pet}`,
  pet_name: pet,
  vaccine_name: vaccine,
  administered_on: "2025-01-01",
  next_due_on: due,
});

test("days between calendar dates, in either direction", () => {
  assert.equal(daysBetween("2026-12-14", "2026-12-14"), 0);
  assert.equal(daysBetween("2026-12-14", "2027-01-03"), 20);
  assert.equal(daysBetween("2026-12-14", "2026-12-02"), -12);
  assert.equal(daysBetween("2026-02-28", "2026-03-01"), 1);
});

test("due labels say how late or how soon, with the date", () => {
  const today = "2026-12-14";
  assert.equal(dueLabel("2026-12-13", today), "Overdue by 1 day · was due 13 Dec 2026");
  assert.equal(dueLabel("2026-12-02", today), "Overdue by 12 days · was due 2 Dec 2026");
  assert.equal(dueLabel("2026-12-14", today), "Due today · 14 Dec 2026");
  assert.equal(dueLabel("2026-12-15", today), "Due tomorrow · 15 Dec 2026");
  assert.equal(dueLabel("2027-01-10", today), "Due in 27 days · 10 Jan 2027");
});

test("attention list: overdue first (most overdue first), then upcoming soonest first", () => {
  const items = attentionItems(
    dashboard({
      upcoming_checkups: [
        checkup("Biscuit", "2026-12-30"),
        checkup("Miso", "2026-12-10", true),
        checkup("Pepper", "2026-12-16"),
      ],
      overdue_vaccinations: [
        vaccination("Juniper", "Rabies", "2026-11-02"),
        vaccination("Olive", "DHPP", "2026-12-12"),
      ],
    }),
    "2026-12-14",
  );
  assert.deepEqual(
    items.map((item) => [item.petName, item.what, item.overdue]),
    [
      ["Juniper", "Rabies vaccination", true],
      ["Miso", "Checkup", true],
      ["Olive", "DHPP vaccination", true],
      ["Pepper", "Checkup", false],
      ["Biscuit", "Checkup", false],
    ],
  );
});

test("attention list: equal dates tie-break by pet name, then by what is due; keys are unique", () => {
  const items = attentionItems(
    dashboard({
      upcoming_checkups: [checkup("Zed", "2026-12-01", true)],
      overdue_vaccinations: [
        vaccination("Zed", "Rabies", "2026-12-01"),
        vaccination("Abe", "Rabies", "2026-12-01"),
        vaccination("Zed", "DHPP", "2026-12-01"),
      ],
    }),
    "2026-12-14",
  );
  assert.deepEqual(
    items.map((item) => `${item.petName}:${item.what}`),
    ["Abe:Rabies vaccination", "Zed:Checkup", "Zed:DHPP vaccination", "Zed:Rabies vaccination"],
  );
  assert.equal(new Set(items.map((item) => item.key)).size, items.length);
});

test("attention list: a checkup the API sent before midnight is treated as overdue once its date has passed", () => {
  const [item] = attentionItems(dashboard({ upcoming_checkups: [checkup("Miso", "2026-12-13", false)] }), "2026-12-14");
  assert.equal(item.overdue, true);
});

test("attention list is empty when nothing is due", () => {
  assert.deepEqual(attentionItems(dashboard(), "2026-12-14"), []);
});

test("pet totals include every status; in care means available or reserved", () => {
  assert.equal(petTotal(dashboard()), 7);
  assert.equal(inCare(dashboard()), 4);
  assert.equal(petTotal(dashboard({ pets: { available: 0, reserved: 0, adopted: 0, archived: 0 } })), 0);
});
