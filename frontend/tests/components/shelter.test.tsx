import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { ArchiveControl } from "@/components/shelter/archive-control";
import { PetFormFields } from "@/components/shelter/pet-form-fields";
import { PetTable } from "@/components/shelter/pet-table";
import { PhotoManager } from "@/components/shelter/photo-manager";
import { emptyFormErrors } from "@/lib/api/validation";
import { EMPTY_PET_FORM, formValuesFromPet } from "@/lib/shelter/pet-form";

import { pet, petDetail } from "../support/pets";

const noop = async () => {};

test("pet table: one row per pet with name, status, details and a manage link", () => {
  const html = renderToStaticMarkup(
    <PetTable pets={[pet(), pet({ id: "p2", name: "Miso", species: "cat", status: "reserved", breed: null })]} />,
  );
  assert.equal(html.match(/<li /g)?.length, 2);
  assert.match(html, /href="\/shelter\/pets\/00000000-0000-4000-8000-000000000001"/);
  assert.match(html, /aria-label="Manage Miso"/);
  assert.match(html, /Reserved/);
  assert.match(html, /Beagle mix/);
  assert.match(html, /2 yrs 2 mo · Medium/);
});

test("pet form fields: labels are linked, errors are announced on the right field, and values prefill", () => {
  const errors = {
    ...emptyFormErrors(),
    fields: { name: "Enter the pet’s name", age_months: "Months must be between 0 and 11" },
  };
  const html = renderToStaticMarkup(
    <PetFormFields values={formValuesFromPet(pet({ age_months: 27 }))} errors={errors} disabled={false} />,
  );
  assert.match(html, /<label for="[^"]+"[^>]*>Name<\/label><input[^>]*aria-invalid="true"/);
  assert.match(html, /Enter the pet’s name/);
  assert.match(html, /id="age-error"[^>]*>Months must be between 0 and 11/);
  assert.match(html, /aria-describedby="age-hint age-error"/);
  assert.match(html, /name="age_years"[^>]*value="2"|value="2"[^>]*name="age_years"/);
  assert.match(html, /name="age_months"[^>]*value="3"|value="3"[^>]*name="age_months"/);
  assert.match(html, /maxLength="80"/);
});

test("pet form fields: an empty form asks for a species and disables everything while saving", () => {
  const html = renderToStaticMarkup(<PetFormFields values={EMPTY_PET_FORM} errors={emptyFormErrors()} disabled />);
  assert.match(html, /<option value="" disabled="" selected="">Choose…<\/option>/);
  assert.equal(html.includes(`aria-invalid="`), false);
  const controls = html.match(/<(input|select|textarea)\b[^>]*>/g) ?? [];
  assert.equal(controls.length, 11);
  for (const control of controls) assert.match(control, /disabled=""/);
});

test("pet form fields: new pets can't pick Other, and birds choose from the approved list", () => {
  const empty = renderToStaticMarkup(<PetFormFields values={EMPTY_PET_FORM} errors={emptyFormErrors()} disabled={false} />);
  assert.deepEqual(
    [...empty.matchAll(/<option value="(\w+)">/g)].map((match) => match[1]).filter((v) => ["dog", "cat", "rabbit", "bird", "other"].includes(v)),
    ["dog", "cat", "rabbit", "bird"],
  );
  assert.match(empty, /name="breed"/);
  const bird = renderToStaticMarkup(
    <PetFormFields values={formValuesFromPet(pet({ species: "bird", breed: "Cockatiel" }))} errors={emptyFormErrors()} disabled={false} />,
  );
  assert.match(bird, />Type of bird</);
  for (const name of ["Budgie", "Cockatiel", "Lovebird", "Finch"]) assert.match(bird, new RegExp(`<option value="${name}"`));
  assert.match(bird, /<option value="Cockatiel" selected="">/);
});

test("pet form fields: legacy values stay selectable and are marked as no longer listed", () => {
  const other = renderToStaticMarkup(
    <PetFormFields values={formValuesFromPet(pet({ species: "other", breed: null }))} errors={emptyFormErrors()} disabled={false} />,
  );
  assert.match(other, /<option value="other" selected="">Other \(no longer listed\)<\/option>/);
  const ringneck = renderToStaticMarkup(
    <PetFormFields values={formValuesFromPet(pet({ species: "bird", breed: "Ringneck parrot" }))} errors={emptyFormErrors()} disabled={false} />,
  );
  assert.match(ringneck, /<option value="Ringneck parrot" selected="">Ringneck parrot \(no longer listed\)<\/option>/);
});

test("photo manager: shows the count, the main photo badge, and actions only for non-main photos", () => {
  const detail = petDetail({
    photos: [
      {
        id: "a",
        url: "https://res.cloudinary.com/x/image/upload/v1/a.jpg",
        is_primary: true,
        created_at: "2026-11-01T00:00:00Z",
      },
      {
        id: "b",
        url: "https://res.cloudinary.com/x/image/upload/v1/b.jpg",
        is_primary: false,
        created_at: "2026-11-02T00:00:00Z",
      },
    ],
  });
  const html = renderToStaticMarkup(
    <PhotoManager pet={detail} locked={false} onUpload={noop} onSetPrimary={noop} onDelete={noop} />,
  );
  assert.match(html, /2 of 10/);
  assert.equal(html.match(/Main photo</g)?.length, 1);
  assert.equal(html.match(/Make main/g)?.length, 1);
  assert.match(html, /aria-label="Make photo 2 the main photo"/);
  assert.equal(html.match(/aria-label="Delete photo \d"/g)?.length, 2);
  assert.match(html, /accept="image\/jpeg,image\/png,image\/webp"/);
  assert.match(html, /Add photo/);
});

test("photo manager: locked pets show photos without any actions; full pets can't add more", () => {
  const photos = Array.from({ length: 10 }, (_, i) => ({
    id: `p${i}`,
    url: `https://res.cloudinary.com/x/image/upload/v1/${i}.jpg`,
    is_primary: i === 0,
    created_at: "2026-11-01T00:00:00Z",
  }));
  const locked = renderToStaticMarkup(
    <PhotoManager pet={petDetail({ photos })} locked onUpload={noop} onSetPrimary={noop} onDelete={noop} />,
  );
  assert.equal(/Make main|Delete|Add photo|type="file"/.test(locked), false);
  const full = renderToStaticMarkup(
    <PhotoManager pet={petDetail({ photos })} locked={false} onUpload={noop} onSetPrimary={noop} onDelete={noop} />,
  );
  assert.match(full, /maximum of 10 photos/);
  assert.match(full, /<button[^>]*disabled=""[^>]*>Add photo/);
});

test("photo manager: no photos shows an empty message", () => {
  const html = renderToStaticMarkup(
    <PhotoManager pet={petDetail()} locked={false} onUpload={noop} onSetPrimary={noop} onDelete={noop} />,
  );
  assert.match(html, /No photos yet/);
  assert.match(html, /0 of 10/);
});

test("archive control starts unconfirmed and explains that archiving is permanent", () => {
  const html = renderToStaticMarkup(<ArchiveControl name="Biscuit" onArchive={async () => null} />);
  assert.match(html, /Archive Biscuit/);
  assert.match(html, /can’t be undone/);
  assert.match(html, />Archive pet</);
  assert.equal(html.includes("Yes, archive"), false);
});
