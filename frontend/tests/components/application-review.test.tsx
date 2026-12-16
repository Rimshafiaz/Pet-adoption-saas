import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { ApplicationCard } from "@/components/shelter/application-card";
import type { ApplicationStatus, PetStatus, ShelterAdoptionApplicationRead } from "@/lib/api/types";

const application = (status: ApplicationStatus, petStatus: PetStatus, notes: string | null = null) =>
  ({
    id: "a1",
    pet: { id: "p1", name: "Biscuit", species: "dog", status: petStatus },
    status,
    housing_type: "apartment",
    has_garden: true,
    other_pets: "One cat",
    experience: null,
    message: "Hello",
    city: "Lahore",
    contact_phone: "0300 1234567",
    decided_at: status === "pending" ? null : "2026-12-10T10:00:00Z",
    created_at: "2026-12-09T10:00:00Z",
    applicant: { id: "u1", display_name: "Amna Rafiq", email: "amna@example.com" },
    shelter_notes: notes,
  }) satisfies ShelterAdoptionApplicationRead;

const render = (item: ShelterAdoptionApplicationRead) =>
  renderToStaticMarkup(<ApplicationCard application={item} returnTo="/shelter/applications" onChanged={() => {}} />);
const buttons = (html: string) => [...html.matchAll(/<button[^>]*>([^<]*)<\/button>/g)].map((m) => m[1]);

test("a pending application for an available pet offers approve and reject, with answers, contact and pet link", () => {
  const html = render(application("pending", "available", "Called on Tuesday"));
  assert.deepEqual(buttons(html), ["Approve", "Reject"]);
  assert.match(html, /href="mailto:amna@example.com"/);
  assert.match(html, /Apartment/);
  assert.match(html, /One cat/);
  assert.match(html, /Not given/);
  assert.match(html, /href="tel:03001234567"/);
  assert.match(html, /Lahore/);
  assert.match(html, /Your notes \(private\)/);
  assert.match(html, /Called on Tuesday/);
  assert.match(html, /href="\/shelter\/pets\/p1"/);
});

test("an approved application on a reserved pet offers complete adoption and revoke; closed ones offer nothing", () => {
  assert.deepEqual(buttons(render(application("approved", "reserved"))), ["Complete adoption", "Revoke approval"]);
  assert.deepEqual(buttons(render(application("pending", "reserved"))), ["Reject"]);
  assert.match(render(application("pending", "reserved")), /reserved for another applicant/);
  for (const [status, pet] of [
    ["approved", "adopted"],
    ["rejected", "available"],
    ["withdrawn", "available"],
  ] as const) {
    assert.deepEqual(buttons(render(application(status, pet))), [], `${status}/${pet}`);
  }
  assert.doesNotMatch(render(application("pending", "available")), /Your notes/);
});
