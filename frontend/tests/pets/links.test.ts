import assert from "node:assert/strict";
import { test } from "node:test";

import { cloudinaryUrl } from "@/lib/images/loader";
import { DEFAULT_FILTERS } from "@/lib/pets/filters";
import { backHref, detailHref, resultSummary } from "@/lib/pets/links";

test("detail links carry the browse filters, and the back link rebuilds them safely", () => {
  const filters = { ...DEFAULT_FILTERS, species: "cat" as const, page: 2 };
  const href = detailHref("abc", filters);
  assert.equal(href, "/pets/abc?from=species%3Dcat%26page%3D2");
  const from = new URL(href, "http://x").searchParams.get("from") ?? undefined;
  assert.equal(backHref(from), "/pets?species=cat&page=2");
  assert.equal(detailHref("abc", DEFAULT_FILTERS), "/pets/abc");
});

test("back links ignore anything that isn't a known filter", () => {
  assert.equal(backHref(undefined), "/pets");
  assert.equal(backHref(["species=dog"]), "/pets");
  assert.equal(backHref("//evil.example"), "/pets");
  assert.equal(backHref("species=dragon&next=https://evil.example&page=2"), "/pets?page=2");
});

test("result summaries name the status and handle singular and zero", () => {
  assert.equal(resultSummary(1, "available"), "1 pet available for adoption");
  assert.equal(resultSummary(18, "adopted"), "18 pets adopted");
  assert.equal(resultSummary(0, "reserved"), "No pets reserved");
});

test("Cloudinary upload URLs get a width-limited, auto-format transformation", () => {
  const src = "https://res.cloudinary.com/demo/image/upload/v1712/pet-adoption/development/pets/a/b.jpg";
  assert.equal(
    cloudinaryUrl(src, 640),
    "https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,c_limit,w_640/v1712/pet-adoption/development/pets/a/b.jpg",
  );
});

test("non-Cloudinary, non-https and malformed sources are returned unchanged", () => {
  for (const src of [
    "http://res.cloudinary.com/demo/image/upload/a.jpg",
    "https://evil.example/image/upload/a.jpg",
    "https://res.cloudinary.com/demo/video/upload/a.mp4",
    "/local/test.jpg",
    "not a url",
  ]) {
    assert.equal(cloudinaryUrl(src, 320), src);
  }
});
