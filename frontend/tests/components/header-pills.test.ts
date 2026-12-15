import assert from "node:assert/strict";
import { test } from "node:test";

import { DARK_PILL, PILL } from "@/components/layout/header-nav";

test("the dark Sign up pill darkens on hover instead of fading into the yellow header", () => {
  const classes = DARK_PILL.split(/\s+/);
  assert.ok(classes.includes("bg-ink"));
  assert.ok(classes.includes("text-yellow"));
  assert.deepEqual(
    classes.filter((name) => name.startsWith("hover:bg-")),
    ["hover:bg-black"],
  );
});

test("plain header links keep their light hover tint", () => {
  assert.ok(PILL.split(/\s+/).includes("hover:bg-ink/8"));
});
