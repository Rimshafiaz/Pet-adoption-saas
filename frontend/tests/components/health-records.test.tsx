import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { CheckupFields, VaccinationFields } from "@/components/shelter/health-record-fields";
import { HealthRecords, type HealthActions } from "@/components/shelter/health-records";
import { emptyFormErrors } from "@/lib/api/validation";
import { EMPTY_CHECKUP, EMPTY_VACCINATION } from "@/lib/shelter/health-form";

import { petDetail } from "../support/pets";

const noop = async () => {};
const actions: HealthActions = {
  addVaccination: noop,
  updateVaccination: noop,
  deleteVaccination: noop,
  addCheckup: noop,
  updateCheckup: noop,
  deleteCheckup: noop,
};

const withRecords = petDetail({
  vaccinations: [
    {
      id: "v1",
      vaccine_name: "Rabies",
      administered_on: "2024-01-10",
      next_due_on: "2025-01-10",
      administered_by: "Dr. Amna",
      created_at: "2024-01-10T00:00:00Z",
    },
  ],
  health_checkups: [
    {
      id: "c1",
      checkup_date: "2026-11-01",
      vet_name: "Dr. Amna",
      weight_kg: "12.50",
      vet_notes: "Healthy",
      next_checkup_date: "2026-11-15",
      created_at: "2026-11-01T00:00:00Z",
    },
  ],
  last_checkup_date: "2026-11-01",
  next_checkup_date: "2026-11-15",
});

const render = (locked: boolean, pet = withRecords) =>
  renderToStaticMarkup(<HealthRecords pet={pet} locked={locked} today="2026-12-14" actions={actions} />);

test("editable pets get add, edit and delete controls, records, derived dates and overdue markers", () => {
  const html = render(false);
  assert.match(html, /<section id="health" aria-labelledby="health-title"/);
  assert.match(html, />Add vaccination</);
  assert.match(html, />Add checkup</);
  assert.equal(html.match(/>Edit</g)?.length, 2);
  assert.equal(html.match(/>Delete</g)?.length, 2);
  assert.match(html, /Rabies/);
  assert.match(html, /Given 10 Jan 2024/);
  assert.match(html, /Weight: 12.5 kg/);
  assert.match(html, /Last checkup <b[^>]*>1 Nov 2026<\/b>/);
  assert.match(html, /Next checkup <b[^>]*>15 Nov 2026<\/b>/);
  assert.equal(html.match(/>Overdue</g)?.length, 2);
  assert.equal(html.includes("read-only"), false);
});

test("locked pets show the same records read-only, with no controls", () => {
  const html = render(true);
  assert.match(html, /Health records are read-only for adopted and archived pets/);
  assert.equal(/>(Add vaccination|Add checkup|Edit|Delete)</.test(html), false);
  assert.match(html, /Rabies/);
});

test("empty lists say nothing is recorded yet", () => {
  const html = render(false, petDetail());
  assert.match(html, /No vaccinations recorded yet/);
  assert.match(html, /No checkups recorded yet/);
  assert.match(html, /none recorded/);
  assert.match(html, /not scheduled/);
});

test("fields are labelled, link their errors, and stop dates in the future", () => {
  const errors = { ...emptyFormErrors(), fields: { administered_on: "This date can’t be in the future" } };
  const html = renderToStaticMarkup(
    <VaccinationFields values={EMPTY_VACCINATION} errors={errors} disabled={false} today="2026-12-14" />,
  );
  for (const name of ["vaccine_name", "administered_on", "next_due_on", "administered_by"]) {
    assert.match(html, new RegExp(`name="${name}"`));
  }
  assert.match(html, /name="administered_on"[^>]*max="2026-12-14"|max="2026-12-14"[^>]*name="administered_on"/);
  const invalid = html.match(/<input[^>]*aria-invalid="true"[^>]*>/g) ?? [];
  assert.equal(invalid.length, 1);
  const describedBy = invalid[0].match(/aria-describedby="([^"]+)"/)?.[1] ?? "";
  assert.match(html, new RegExp(`id="${describedBy}"[^>]*>This date can’t be in the future`));
  const checkup = renderToStaticMarkup(
    <CheckupFields values={EMPTY_CHECKUP} errors={emptyFormErrors()} disabled today="2026-12-14" />,
  );
  assert.match(checkup, /name="weight_kg"[^>]*inputMode="decimal"|inputMode="decimal"[^>]*name="weight_kg"/);
  assert.match(checkup, /name="checkup_date"[^>]*max="2026-12-14"|max="2026-12-14"[^>]*name="checkup_date"/);
  assert.equal(checkup.match(/disabled=""/g)?.length, 5);
});
