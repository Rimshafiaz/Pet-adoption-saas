import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { test } from "node:test";

const APP = join(process.cwd(), "app");

function files(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? files(join(dir, entry.name)) : [join(dir, entry.name)],
  );
}

test("layouts with child pages use a title template, so nested page titles keep the site suffix", () => {
  const all = files(APP);
  const plainTitle = /metadata[^=]*=\s*\{\s*title:\s*["'`]/;
  const offenders = all
    .filter((file) => file.endsWith("layout.tsx") && plainTitle.test(readFileSync(file, "utf8")))
    .filter((layout) => {
      const dir = layout.slice(0, -"layout.tsx".length);
      return all.some((file) => file.endsWith("page.tsx") && file.startsWith(dir) && file !== `${dir}page.tsx`);
    })
    .map((layout) => relative(APP, layout));
  assert.deepEqual(offenders, []);
});
