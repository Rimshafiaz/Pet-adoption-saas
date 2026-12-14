import assert from "node:assert/strict";
import { test } from "node:test";

import {
  breedOrSpecies,
  cardFacts,
  daysListed,
  formatDate,
  formatWeight,
  listedLabel,
  longAge,
  selectFeatured,
  shortAge,
  spayNeuterLabel,
} from "@/lib/pets/format";

import { pet } from "../support/pets";

test("ages: unknown, months only, whole years, years and months", () => {
  assert.equal(shortAge(null), "Age unknown");
  assert.equal(shortAge(0), "0 mo");
  assert.equal(shortAge(11), "11 mo");
  assert.equal(shortAge(12), "1 yr");
  assert.equal(shortAge(26), "2 yrs 2 mo");
  assert.equal(longAge(null), "Unknown");
  assert.equal(longAge(1), "1 month");
  assert.equal(longAge(13), "1 year 1 month");
  assert.equal(longAge(36), "3 years");
});

test("breed falls back to species when missing or blank", () => {
  assert.equal(breedOrSpecies(pet()), "Beagle mix");
  assert.equal(breedOrSpecies(pet({ breed: null, species: "cat" })), "Cat");
  assert.equal(breedOrSpecies(pet({ breed: "   ", species: "bird" })), "Bird");
});

test("card facts never mention vaccinations", () => {
  assert.equal(cardFacts(pet()), "Beagle mix · 2 yrs 2 mo · Medium · Male");
  assert.equal(
    cardFacts(pet({ age_months: null, size: "unknown", sex: "unknown" })),
    "Beagle mix · Age unknown · Size unknown · Sex unknown",
  );
  assert.doesNotMatch(cardFacts(pet()), /vaccin/i);
});

test("days listed counts UTC calendar days and never goes negative", () => {
  const now = new Date("2026-12-14T00:30:00Z");
  assert.equal(daysListed("2026-12-14T00:10:00Z", now), 0);
  assert.equal(daysListed("2026-12-13T23:59:00Z", now), 1);
  assert.equal(daysListed("2026-11-14T12:00:00Z", now), 30);
  assert.equal(daysListed("2026-12-20T00:00:00Z", now), 0);
  assert.equal(listedLabel("2026-12-14T00:10:00Z", now), "Listed today");
  assert.equal(listedLabel("2026-12-13T08:00:00Z", now), "Listed yesterday");
  assert.equal(listedLabel("2026-12-04T08:00:00+05:00", now), "Listed 10 days ago");
});

test("dates are formatted in UTC so date-only values never shift a day", () => {
  assert.equal(formatDate("2026-01-09"), "9 Jan 2026");
  assert.equal(formatDate("2026-12-31"), "31 Dec 2026");
});

test("weights: decimal strings become kg, invalid or missing give null", () => {
  assert.equal(formatWeight("12.50"), "12.5 kg");
  assert.equal(formatWeight(null), null);
  assert.equal(formatWeight("n/a"), null);
});

test("spay/neuter wording depends on sex and status", () => {
  assert.equal(spayNeuterLabel("yes", "female"), "Spayed");
  assert.equal(spayNeuterLabel("yes", "male"), "Neutered");
  assert.equal(spayNeuterLabel("no", "female"), "Not spayed");
  assert.equal(spayNeuterLabel("no", "unknown"), "Not spayed or neutered");
  assert.equal(spayNeuterLabel("unknown", "male"), "Unknown");
});

test("featured pet: the longest listed on this page, shown once, only with 3 or more pets", () => {
  const a = pet({ id: "a", created_at: "2026-10-01T00:00:00Z" });
  const b = pet({ id: "b", created_at: "2026-09-01T00:00:00Z" });
  const c = pet({ id: "c", created_at: "2026-11-01T00:00:00Z" });
  const { featured, rest } = selectFeatured([a, b, c]);
  assert.equal(featured, b);
  assert.deepEqual(rest, [a, c]);
  assert.ok(!rest.includes(b));
  assert.deepEqual(selectFeatured([a, b]), { featured: null, rest: [a, b] });
  assert.deepEqual(selectFeatured([]), { featured: null, rest: [] });
});

test("featured ties are broken by id so the choice is stable", () => {
  const same = "2026-09-01T00:00:00Z";
  const x = pet({ id: "x", created_at: same });
  const y = pet({ id: "y", created_at: same });
  const z = pet({ id: "z", created_at: "2026-10-01T00:00:00Z" });
  assert.equal(selectFeatured([y, z, x]).featured, x);
  assert.equal(selectFeatured([x, y, z]).featured, x);
});
