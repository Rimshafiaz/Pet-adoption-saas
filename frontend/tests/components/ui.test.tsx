import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { Button, ButtonLink, buttonClasses } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Count } from "@/components/ui/count";
import { Checkbox, Field, Input, Select } from "@/components/ui/field";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { StatusPill, statusLabel, type PillStatus } from "@/components/ui/status-pill";

function attr(html: string, element: string, name: string): string | undefined {
  const tag = html.match(new RegExp(`<${element}\\b[^>]*>`))?.[0] ?? "";
  return tag.match(new RegExp(`\\s${name}="([^"]*)"`))?.[1];
}

test("Button defaults to type=button and forwards disabled and aria attributes", () => {
  const html = renderToStaticMarkup(
    <Button variant="primary" disabled aria-label="Save">
      Save
    </Button>,
  );
  assert.equal(attr(html, "button", "type"), "button");
  assert.match(html, /disabled=""/);
  assert.equal(attr(html, "button", "aria-label"), "Save");
  assert.match(attr(html, "button", "class") ?? "", /bg-coral/);
});

test("Button keeps an explicit submit type", () => {
  assert.equal(attr(renderToStaticMarkup(<Button type="submit">Go</Button>), "button", "type"), "submit");
});

test("every button variant and size produces distinct classes", () => {
  const variants = ["primary", "dark", "secondary", "quiet", "danger"] as const;
  const classes = variants.map((variant) => buttonClasses({ variant }));
  assert.equal(new Set(classes).size, variants.length);
  assert.notEqual(buttonClasses({ size: "sm" }), buttonClasses({ size: "md" }));
  assert.match(buttonClasses({ size: "icon" }), /rounded-full/);
});

test("ButtonLink renders a real link with button styling", () => {
  const html = renderToStaticMarkup(
    <ButtonLink href="/pets" variant="dark">
      Browse
    </ButtonLink>,
  );
  assert.equal(attr(html, "a", "href"), "/pets");
  assert.match(attr(html, "a", "class") ?? "", /bg-ink/);
});

test("Field links its label, hint and error to the control", () => {
  const html = renderToStaticMarkup(
    <Field label="Age" hint="In months" error="Must be positive">
      {(control) => <Input {...control} name="age" />}
    </Field>,
  );
  const id = attr(html, "input", "id");
  assert.ok(id);
  assert.equal(attr(html, "label", "for"), id);
  assert.equal(attr(html, "input", "aria-invalid"), "true");
  const describedBy = (attr(html, "input", "aria-describedby") ?? "").split(" ");
  assert.equal(describedBy.length, 2);
  for (const part of describedBy) assert.match(html, new RegExp(`id="${part}"`));
  assert.match(html, /Must be positive/);
  assert.match(html, /In months/);
});

test("Field without hint or error sets no aria-invalid or aria-describedby", () => {
  const html = renderToStaticMarkup(<Field label="Name">{(control) => <Input {...control} />}</Field>);
  assert.equal(attr(html, "input", "aria-invalid"), undefined);
  assert.equal(attr(html, "input", "aria-describedby"), undefined);
});

test("Field ids are unique per field", () => {
  const html = renderToStaticMarkup(
    <>
      <Field label="A">{(control) => <Input {...control} />}</Field>
      <Field label="B">{(control) => <Select {...control} />}</Field>
    </>,
  );
  const ids = [...html.matchAll(/ id="([^"]+)"/g)].map((match) => match[1]);
  assert.equal(new Set(ids).size, ids.length);
  assert.equal(ids.length, 2);
});

test("Checkbox is a labelled checkbox input", () => {
  const html = renderToStaticMarkup(<Checkbox label="Has a garden" name="garden" defaultChecked />);
  assert.match(html, /^<label/);
  assert.equal(attr(html, "input", "type"), "checkbox");
  assert.match(html, /checked=""/);
  assert.match(html, /Has a garden/);
});

test("Chip exposes its state with aria-pressed", () => {
  assert.equal(attr(renderToStaticMarkup(<Chip pressed>Dogs</Chip>), "button", "aria-pressed"), "true");
  assert.equal(attr(renderToStaticMarkup(<Chip pressed={false}>Cats</Chip>), "button", "aria-pressed"), "false");
});

test("Count gives screen readers a label instead of a bare number", () => {
  const html = renderToStaticMarkup(<Count value={3} label="3 saved pets" />);
  assert.match(html, /aria-hidden="true">3</);
  assert.match(html, /class="sr-only">3 saved pets</);
});

test("every status has a readable label and a pill", () => {
  const statuses: PillStatus[] = [
    "available",
    "reserved",
    "adopted",
    "archived",
    "pending",
    "approved",
    "rejected",
    "withdrawn",
    "overdue",
  ];
  for (const status of statuses) {
    const html = renderToStaticMarkup(<StatusPill status={status} />);
    assert.match(html, new RegExp(`>${statusLabel(status)}<`));
    assert.equal(attr(html, "span", "data-status"), status);
  }
});

test("on-plate pills use the paper background", () => {
  assert.match(renderToStaticMarkup(<StatusPill status="available" onPlate />), /bg-paper/);
  assert.match(renderToStaticMarkup(<StatusPill status="available" />), /bg-sage/);
});

test("state components use live regions appropriately", () => {
  assert.equal(attr(renderToStaticMarkup(<LoadingState />), "div", "role"), "status");
  assert.equal(attr(renderToStaticMarkup(<ErrorState message="Down" />), "div", "role"), "alert");
  assert.equal(attr(renderToStaticMarkup(<EmptyState title="Nothing" />), "div", "role"), undefined);
});

test("ErrorState shows a retry button only when retry is possible", () => {
  assert.doesNotMatch(renderToStaticMarkup(<ErrorState message="Down" />), /Try again/);
  assert.match(renderToStaticMarkup(<ErrorState message="Down" onRetry={() => undefined} />), /Try again/);
});
