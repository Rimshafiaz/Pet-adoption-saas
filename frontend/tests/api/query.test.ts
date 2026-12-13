import assert from "node:assert/strict";
import { test } from "node:test";

import { toQuery } from "@/lib/api/query";

test("empty input and only-absent values give an empty string", () => {
  assert.equal(toQuery({}), "");
  assert.equal(toQuery({ a: undefined, b: null, c: "" }), "");
});

test("keeps 0, false and order; converts numbers and booleans", () => {
  assert.equal(
    toQuery({ species: "dog", offset: 0, limit: 12, archived: false }),
    "?species=dog&offset=0&limit=12&archived=false",
  );
});

test("skips NaN and infinite numbers", () => {
  assert.equal(
    toQuery({ min_age_months: Number.NaN, max_age_months: Infinity, x: -Infinity, ok: 3 }),
    "?ok=3",
  );
});

test("encodes reserved and non-ASCII characters", () => {
  assert.equal(toQuery({ q: "a b&c=d?e#f", name: "Zoë" }), "?q=a+b%26c%3Dd%3Fe%23f&name=Zo%C3%AB");
  assert.equal(new URLSearchParams(toQuery({ q: "a b&c=d" }).slice(1)).get("q"), "a b&c=d");
});

test("keeps whitespace-only strings unchanged", () => {
  assert.equal(toQuery({ q: " " }), "?q=+");
});
