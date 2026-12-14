import assert from "node:assert/strict";
import { test } from "node:test";

import type { CheckupRead, VaccinationRead } from "@/lib/api/types";
import { ApiError } from "@/lib/api/request";
import {
  EMPTY_CHECKUP,
  EMPTY_VACCINATION,
  buildCheckupCreate,
  buildCheckupUpdate,
  buildVaccinationCreate,
  buildVaccinationUpdate,
  checkupValuesFrom,
  checkupValuesFromRecord,
  healthFailure,
  healthValidationErrors,
  isIsoDate,
  localToday,
  validateCheckup,
  validateVaccination,
  vaccinationValuesFrom,
  vaccinationValuesFromRecord,
  weightProblem,
} from "@/lib/shelter/health-form";

const TODAY = "2026-12-14";

const vaccination: VaccinationRead = {
  id: "v1",
  vaccine_name: "Rabies",
  administered_on: "2026-01-10",
  next_due_on: "2027-01-10",
  administered_by: "Dr. Amna",
  created_at: "2026-01-10T10:00:00Z",
};

const checkup: CheckupRead = {
  id: "c1",
  checkup_date: "2026-11-01",
  vet_name: "Dr. Amna",
  weight_kg: "12.50",
  vet_notes: "Healthy",
  next_checkup_date: "2027-05-01",
  created_at: "2026-11-01T10:00:00Z",
};

const vValues = (over = {}) => ({ ...vaccinationValuesFromRecord(vaccination), ...over });
const cValues = (over = {}) => ({ ...checkupValuesFromRecord(checkup), ...over });

test("local today uses the user's local calendar date, zero-padded", () => {
  assert.equal(localToday(new Date(2026, 0, 5, 23, 59)), "2026-01-05");
  assert.equal(localToday(new Date(2026, 11, 14, 0, 1)), "2026-12-14");
});

test("ISO dates must be real calendar dates", () => {
  assert.equal(isIsoDate("2026-02-28"), true);
  assert.equal(isIsoDate("2024-02-29"), true);
  for (const bad of ["2026-02-29", "2026-13-01", "2026-1-01", "14/12/2026", "", "2026-12-14T00:00"]) {
    assert.equal(isIsoDate(bad), false, bad);
  }
});

test("form data is read by API field name", () => {
  const form = new FormData();
  form.set("vaccine_name", " Rabies ");
  form.set("administered_on", "2026-01-10");
  assert.deepEqual(vaccinationValuesFrom(form), {
    vaccineName: " Rabies ",
    administeredOn: "2026-01-10",
    nextDueOn: "",
    administeredBy: "",
  });
  const checkupForm = new FormData();
  checkupForm.set("weight_kg", "4.2");
  assert.equal(checkupValuesFrom(checkupForm).weightKg, "4.2");
  assert.equal(checkupValuesFrom(checkupForm).checkupDate, "");
});

test("records become form values; nulls become empty and weight drops trailing zeros", () => {
  assert.deepEqual(checkupValuesFromRecord({ ...checkup, vet_name: null, weight_kg: null, next_checkup_date: null }), {
    checkupDate: "2026-11-01",
    nextCheckupDate: "",
    vetName: "",
    weightKg: "",
    vetNotes: "Healthy",
  });
  assert.equal(checkupValuesFromRecord(checkup).weightKg, "12.5");
});

test("vaccination validation mirrors the backend rules", () => {
  assert.deepEqual(validateVaccination(vValues(), TODAY).fields, {});
  const empty = validateVaccination(EMPTY_VACCINATION, TODAY).fields;
  assert.deepEqual(Object.keys(empty).sort(), ["administered_on", "vaccine_name"]);
  assert.equal(
    validateVaccination(vValues({ vaccineName: "   " }), TODAY).fields.vaccine_name,
    "Enter the vaccine name",
  );
  assert.equal(validateVaccination(vValues({ vaccineName: "x".repeat(120) }), TODAY).fields.vaccine_name, undefined);
  assert.equal(
    validateVaccination(vValues({ vaccineName: ` ${"x".repeat(120)} ` }), TODAY).fields.vaccine_name,
    undefined,
  );
  assert.match(validateVaccination(vValues({ vaccineName: "x".repeat(121) }), TODAY).fields.vaccine_name, /120/);
  assert.equal(
    validateVaccination(vValues({ administeredOn: TODAY, nextDueOn: "" }), TODAY).fields.administered_on,
    undefined,
  );
  assert.match(validateVaccination(vValues({ administeredOn: "2026-12-15" }), TODAY).fields.administered_on, /future/);
  assert.match(validateVaccination(vValues({ administeredOn: "2026-02-30" }), TODAY).fields.administered_on, /valid/);
  assert.equal(validateVaccination(vValues({ nextDueOn: "2026-01-10" }), TODAY).fields.next_due_on, undefined);
  assert.match(validateVaccination(vValues({ nextDueOn: "2026-01-09" }), TODAY).fields.next_due_on, /on or after/);
  assert.equal(validateVaccination(vValues({ nextDueOn: "2030-01-01" }), TODAY).fields.next_due_on, undefined);
  assert.match(validateVaccination(vValues({ administeredBy: "x".repeat(121) }), TODAY).fields.administered_by, /120/);
});

test("checkup validation mirrors the backend rules", () => {
  assert.deepEqual(validateCheckup(cValues(), TODAY).fields, {});
  assert.deepEqual(Object.keys(validateCheckup(EMPTY_CHECKUP, TODAY).fields), ["checkup_date"]);
  assert.match(validateCheckup(cValues({ checkupDate: "2026-12-15" }), TODAY).fields.checkup_date, /future/);
  assert.match(
    validateCheckup(cValues({ nextCheckupDate: "2026-10-31" }), TODAY).fields.next_checkup_date,
    /on or after the checkup date/,
  );
  assert.equal(validateCheckup(cValues({ nextCheckupDate: "2026-11-01" }), TODAY).fields.next_checkup_date, undefined);
  assert.match(validateCheckup(cValues({ vetName: "x".repeat(121) }), TODAY).fields.vet_name, /120/);
  assert.equal(validateCheckup(cValues({ vetNotes: "x".repeat(5000) }), TODAY).fields.vet_notes, undefined);
  assert.match(validateCheckup(cValues({ vetNotes: "x".repeat(5001) }), TODAY).fields.vet_notes, /5,000/);
  assert.match(validateCheckup(cValues({ weightKg: "0" }), TODAY).fields.weight_kg, /more than 0/);
});

test("weight accepts positive numbers below 1000 kg with at most 2 decimals", () => {
  for (const ok of ["", "  ", "12", "12.5", "0.01", ".5", "12.", "999.99", " 4.20 "])
    assert.equal(weightProblem(ok), null, ok);
  assert.match(weightProblem("abc") ?? "", /number/);
  assert.match(weightProblem("12,5") ?? "", /number/);
  assert.match(weightProblem("-3") ?? "", /number/);
  assert.match(weightProblem("1e2") ?? "", /number/);
  assert.match(weightProblem("0.00") ?? "", /more than 0/);
  assert.match(weightProblem("1.234") ?? "", /2 decimal/);
  assert.match(weightProblem("1000") ?? "", /less than 1,000/);
});

test("create bodies trim text, send null for empty optional fields and weight as an exact decimal string", () => {
  assert.deepEqual(
    buildVaccinationCreate({
      vaccineName: " Rabies ",
      administeredOn: "2026-01-10",
      nextDueOn: "",
      administeredBy: "  ",
    }),
    { vaccine_name: "Rabies", administered_on: "2026-01-10", next_due_on: null, administered_by: null },
  );
  assert.deepEqual(
    buildCheckupCreate({
      checkupDate: "2026-11-01",
      nextCheckupDate: "",
      vetName: "",
      weightKg: " 4.50 ",
      vetNotes: "",
    }),
    { checkup_date: "2026-11-01", next_checkup_date: null, vet_name: null, weight_kg: "4.5", vet_notes: null },
  );
});

test("updates contain only changed fields; clearing an optional field sends null", () => {
  assert.deepEqual(buildVaccinationUpdate(vValues(), vaccination), {});
  assert.deepEqual(buildVaccinationUpdate(vValues({ vaccineName: " Rabies " }), vaccination), {});
  assert.deepEqual(buildVaccinationUpdate(vValues({ nextDueOn: "", administeredBy: "" }), vaccination), {
    next_due_on: null,
    administered_by: null,
  });
  assert.deepEqual(buildVaccinationUpdate(vValues({ vaccineName: "DHPP" }), vaccination), { vaccine_name: "DHPP" });
  assert.deepEqual(buildCheckupUpdate(cValues(), checkup), {});
  assert.deepEqual(buildCheckupUpdate(cValues({ weightKg: "12.50" }), checkup), {});
  assert.deepEqual(buildCheckupUpdate(cValues({ weightKg: "13" }), checkup), { weight_kg: "13" });
  assert.deepEqual(buildCheckupUpdate(cValues({ weightKg: "" }), checkup), { weight_kg: null });
  assert.deepEqual(buildCheckupUpdate(cValues({ weightKg: "2" }), { ...checkup, weight_kg: null }), { weight_kg: "2" });
  assert.deepEqual(buildCheckupUpdate(cValues({ vetNotes: "", nextCheckupDate: "" }), checkup), {
    vet_notes: null,
    next_checkup_date: null,
  });
});

const issue = (loc: (string | number)[], msg: string, type = "value_error") => ({ loc, msg, type });

test("server 422s land on the right fields, including whole-form date rules from the backend", () => {
  const error = new ApiError(422, [
    issue(["body"], "Value error, administered_on cannot be in the future"),
    issue(["body", "vaccine_name"], "String should have at most 120 characters", "string_too_long"),
    issue(["body", "next_due_on"], "next_due_on cannot be before administered_on"),
  ]);
  assert.deepEqual(healthValidationErrors(error), {
    fields: {
      administered_on: "This date can’t be in the future",
      vaccine_name: "String should have at most 120 characters",
      next_due_on: "Must be on or after the date given",
    },
    form: [],
  });
  const checkupError = new ApiError(422, [
    issue(["body"], "Value error, next_checkup_date cannot be before checkup_date"),
  ]);
  assert.deepEqual(healthValidationErrors(checkupError)?.fields, {
    next_checkup_date: "Must be on or after the checkup date",
  });
  const unknown = new ApiError(422, [issue(["body"], "Something else")]);
  assert.deepEqual(healthValidationErrors(unknown), { fields: {}, form: ["Something else"] });
  assert.equal(healthValidationErrors(new ApiError(409, "x")), null);
});

test("failures are classified: invalid, locked (409), gone (404), signed out, and messages", () => {
  assert.equal(healthFailure(new ApiError(422, [issue(["body", "vet_name"], "Too long")])).kind, "invalid");
  assert.equal(
    healthFailure(new ApiError(409, "Health records of adopted or archived pets cannot be changed")).kind,
    "locked",
  );
  assert.equal(healthFailure(new ApiError(404, "Not found")).kind, "gone");
  assert.equal(healthFailure(new ApiError(401, "Not authenticated")).kind, "signed-out");
  assert.deepEqual(healthFailure(new ApiError(0, "Network")), {
    kind: "message",
    message: "Couldn’t reach the server. Check your connection and try again.",
  });
  assert.equal(healthFailure(new ApiError(503, "x")).kind, "message");
});
