import assert from "node:assert/strict";
import { test } from "node:test";

import {
  activeFilterCount,
  apiQuery,
  browseHref,
  DEFAULT_FILTERS,
  PAGE_SIZE,
  pageCount,
  parseFilters,
} from "@/lib/pets/filters";

test("empty search params give the defaults (available, page 1)", () => {
  assert.deepEqual(parseFilters({}), DEFAULT_FILTERS);
});

test("valid values are kept and the first of repeated values wins", () => {
  assert.deepEqual(
    parseFilters({ species: ["cat", "dog"], size: "small", sex: "female", age: "young", status: "adopted", page: "3" }),
    { species: "cat", size: "small", sex: "female", age: "young", status: "adopted", page: 3 },
  );
});

test("unknown or malformed values fall back instead of reaching the API", () => {
  const filters = parseFilters({
    species: "dragon",
    size: "SMALL",
    sex: "",
    age: "ancient",
    status: "archived",
    page: "-2",
  });
  assert.deepEqual(filters, DEFAULT_FILTERS);
  for (const page of ["0", "1.5", "abc", "1e3", " 2", "9999999"]) {
    assert.equal(parseFilters({ page }).page, 1, page);
  }
  assert.equal(parseFilters({ page: "999999" }).page, 10_000);
});

test("browseHref omits defaults, resets the page when a filter changes and keeps it otherwise", () => {
  assert.equal(browseHref(DEFAULT_FILTERS), "/pets");
  const filters = { ...DEFAULT_FILTERS, species: "dog" as const, page: 3 };
  assert.equal(browseHref(filters), "/pets?species=dog&page=3");
  assert.equal(browseHref(filters, { size: "large" }), "/pets?species=dog&size=large");
  assert.equal(browseHref(filters, { page: 4 }), "/pets?species=dog&page=4");
  assert.equal(browseHref(filters, { species: null }), "/pets");
  assert.equal(browseHref(DEFAULT_FILTERS, { status: "reserved" }), "/pets?status=reserved");
});

test("browseHref round-trips through parseFilters", () => {
  const filters = {
    species: "rabbit",
    size: "unknown",
    sex: "male",
    age: "senior",
    status: "adopted",
    page: 2,
  } as const;
  const query = new URLSearchParams(browseHref(filters).split("?")[1]);
  assert.deepEqual(parseFilters(Object.fromEntries(query)), filters);
});

test("apiQuery maps age bands to month ranges and pages to offsets", () => {
  assert.deepEqual(apiQuery({ ...DEFAULT_FILTERS, age: "baby", page: 2 }), {
    species: null,
    size: null,
    sex: null,
    min_age_months: 0,
    max_age_months: 11,
    status: "available",
    limit: PAGE_SIZE,
    offset: PAGE_SIZE,
  });
  const senior = apiQuery({ ...DEFAULT_FILTERS, age: "senior" });
  assert.equal(senior.min_age_months, 96);
  assert.equal(senior.max_age_months, null);
  const none = apiQuery(DEFAULT_FILTERS);
  assert.equal(none.min_age_months, undefined);
  assert.equal(none.offset, 0);
});

test("age bands are contiguous and within the API's 0–600 range", () => {
  const bands = ["baby", "young", "adult", "senior"] as const;
  let expectedMin = 0;
  for (const age of bands) {
    const query = apiQuery({ ...DEFAULT_FILTERS, age });
    assert.equal(query.min_age_months, expectedMin, age);
    if (query.max_age_months !== null) expectedMin = Number(query.max_age_months) + 1;
  }
});

test("activeFilterCount counts non-default filters and ignores the page", () => {
  assert.equal(activeFilterCount(DEFAULT_FILTERS), 0);
  assert.equal(activeFilterCount({ ...DEFAULT_FILTERS, page: 5 }), 0);
  assert.equal(
    activeFilterCount({ species: "cat", size: "small", sex: "male", age: "baby", status: "reserved", page: 1 }),
    5,
  );
});

test("pageCount never returns less than one page", () => {
  assert.equal(pageCount(0), 1);
  assert.equal(pageCount(PAGE_SIZE), 1);
  assert.equal(pageCount(PAGE_SIZE + 1), 2);
});
