import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { FormErrorList, ProfileFields } from "@/components/account/profile-fields";
import { LIMITS } from "@/lib/account/onboarding";
import { emptyFormErrors } from "@/lib/api/validation";

const tag = (html: string, name: string, value?: string) =>
  html.match(new RegExp(`<(?:input|textarea)[^>]*name="${name}"${value ? `[^>]*value="${value}"` : ""}[^>]*>`))?.[0] ?? "";

const render = (props: Partial<Parameters<typeof ProfileFields>[0]> = {}) =>
  renderToStaticMarkup(<ProfileFields errors={emptyFormErrors()} {...props} />);

test("both account types are offered as required radio buttons in a labelled group, with none chosen by default", () => {
  const html = render();
  assert.match(html, /<fieldset[^>]*>\s*<legend[^>]*>Account type<\/legend>/);
  assert.equal((html.match(/type="radio"/g) ?? []).length, 2);
  for (const value of ["adopter", "shelter"]) {
    const radio = tag(html, "role", value);
    assert.match(radio, /required=""/, value);
    assert.doesNotMatch(radio, /\schecked=""/, value);
  }
});

test("without the shelter role, only the person's name is asked for", () => {
  for (const role of ["", "adopter"]) {
    const html = render({ defaultRole: role });
    assert.match(html, />Your name</);
    assert.match(html, /autoComplete="name"|autocomplete="name"/);
    for (const name of ["city", "phone", "description"]) assert.equal(html.includes(`name="${name}"`), false, name);
  }
});

test("the shelter role asks for the shelter's name and required public contact details", () => {
  const html = render({ defaultRole: "shelter" });
  assert.match(html, />Shelter name</);
  assert.match(tag(html, "role", "shelter"), /\schecked=""/);
  for (const name of ["city", "address", "phone", "contact_email"]) assert.match(tag(html, name), /required=""/);
  assert.doesNotMatch(tag(html, "description"), /required=""/);
  assert.match(html, /Shown publicly:/);
  assert.match(html, /not your sign-in email/);
  assert.match(tag(html, "contact_email"), /type="email"/);
  assert.match(tag(html, "display_name"), new RegExp(`maxLength="${LIMITS.displayName}"`));
  assert.match(tag(html, "city"), new RegExp(`maxLength="${LIMITS.city}"`));
  assert.match(tag(html, "phone"), /type="tel"/);
});

test("field errors from the backend's keys are shown on their fields and linked for screen readers", () => {
  const html = render({
    defaultRole: "shelter",
    errors: { fields: { display_name: "Name error", "shelter.city": "City error", role: "Role error" }, form: [] },
  });
  for (const message of ["Name error", "City error", "Role error"]) assert.match(html, new RegExp(message));
  assert.equal((html.match(/aria-invalid="true"/g) ?? []).length, 2);
  assert.match(html, /<fieldset[^>]*aria-describedby="role-error"/);
  assert.match(html, /id="role-error"/);
});

test("all fields can be disabled while a request is in flight", () => {
  const html = render({ defaultRole: "shelter", disabled: true });
  assert.equal((html.match(/disabled=""/g) ?? []).length, 8);
});

test("form-level errors are announced as one alert, and nothing renders without errors", () => {
  assert.equal(renderToStaticMarkup(<FormErrorList errors={[]} />), "");
  const html = renderToStaticMarkup(<FormErrorList errors={["One", "Two"]} />);
  assert.match(html, /role="alert"/);
  assert.match(html, /One.*Two/);
});
