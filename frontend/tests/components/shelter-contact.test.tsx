import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { ShelterContact } from "@/components/pets/shelter-contact";
import type { PublicShelterRead } from "@/lib/api/types";

const SHELTER: PublicShelterRead = {
  id: "s1",
  name: "Lahore Rescue",
  city: "Lahore",
  address: "12 Canal Road, Johar Town",
  phone: "+92 300-1234567",
  contact_email: "hello@lahorerescue.example",
  description: "Dogs and cats",
};

const render = (shelter: PublicShelterRead) => renderToStaticMarkup(<ShelterContact shelter={shelter} petName="Bella" />);

test("the shelter's public contact details link to phone, email and maps", () => {
  const html = render(SHELTER);
  assert.match(html, /Provided by/);
  assert.match(html, /<h2[^>]*>Lahore Rescue<\/h2>/);
  assert.match(html, /href="tel:\+923001234567"/);
  assert.match(html, /href="mailto:hello@lahorerescue.example"/);
  assert.match(html, /href="https:\/\/www.google.com\/maps\/search\/\?api=1&amp;query=12%20Canal%20Road%2C%20Johar%20Town%2C%20Lahore"/);
  assert.match(html, /target="_blank" rel="noopener noreferrer"/);
  assert.match(html, /Dogs and cats/);
});

test("missing details are left out instead of showing empty rows", () => {
  const html = render({ ...SHELTER, address: null, phone: null, contact_email: null, description: null });
  assert.match(html, /Lahore/);
  for (const absent of ["Address", "Phone", "Email", "tel:", "mailto:", "google.com/maps"]) {
    assert.doesNotMatch(html, new RegExp(absent), absent);
  }
});
