import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { ApplicationFields } from "@/components/adopter/application-fields";
import { emptyFormErrors } from "@/lib/api/validation";

const inputs = (html: string, name: string) =>
  (html.match(/<input[^>]*>/g) ?? []).filter((tag) => tag.includes(`name="${name}"`));

test("application fields: required housing choice, optional garden defaulting to not specified, 2,000-character answers", () => {
  const html = renderToStaticMarkup(<ApplicationFields errors={emptyFormErrors()} disabled={false} />);
  const housing = inputs(html, "housing_type");
  assert.deepEqual(
    housing.map((tag) => tag.match(/value="([^"]*)"/)?.[1]),
    ["house", "apartment", "other"],
  );
  assert.ok(housing.every((tag) => tag.includes('required=""')));
  const garden = inputs(html, "has_garden");
  assert.deepEqual(
    garden.map((tag) => [tag.match(/value="([^"]*)"/)?.[1], tag.includes('checked=""')]),
    [
      ["yes", false],
      ["no", false],
      ["", true],
    ],
  );
  assert.ok(garden.every((tag) => !tag.includes("required")));
  for (const name of ["other_pets", "experience", "message"]) {
    const area = html.match(new RegExp(`<textarea[^>]*name="${name}"[^>]*>`))?.[0] ?? "";
    assert.match(area, /maxLength="2000"/, name);
  }
});

test("application field errors are linked and marked invalid, and fields can be disabled", () => {
  const errors = {
    fields: { housing_type: "Choose your type of home", message: "Use 2,000 characters or fewer" },
    form: [],
  };
  const html = renderToStaticMarkup(<ApplicationFields errors={errors} disabled />);
  const fieldset = html.match(/<fieldset[^>]*>/)?.[0] ?? "";
  assert.match(fieldset, /aria-describedby="housing_type-error"/);
  assert.match(fieldset, /aria-invalid="true"/);
  assert.match(html, /id="housing_type-error"[^>]*>Choose your type of home/);
  assert.match(
    html,
    /<textarea[^>]*aria-invalid="true"[^>]*name="message"|<textarea[^>]*name="message"[^>]*aria-invalid="true"/,
  );
  assert.equal((html.match(/disabled=""/g) ?? []).length, 9);
});
