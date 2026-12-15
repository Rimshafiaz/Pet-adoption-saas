import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { FilterBar } from "@/components/pets/filter-bar";
import { HealthSection } from "@/components/pets/health-section";
import { Pagination } from "@/components/pets/pagination";
import { PetCard } from "@/components/pets/pet-card";
import { PetGrid } from "@/components/pets/pet-grid";
import { DEFAULT_FILTERS, PAGE_SIZE } from "@/lib/pets/filters";

import { pet, petDetail } from "../support/pets";

const NOW = new Date("2026-12-14T12:00:00Z");

function link(html: string, text: string): string {
  return html.match(new RegExp(`<a\\b[^>]*>${text}</a>`))?.[0] ?? "";
}

function count(html: string, pattern: RegExp): number {
  return html.match(new RegExp(pattern.source, "g"))?.length ?? 0;
}

test("pet card links the name, shows facts, status and listing age, and never vaccination status", () => {
  const html = renderToStaticMarkup(<PetCard pet={pet()} href="/pets/1" now={NOW} />);
  assert.match(html, /<a[^>]*href="\/pets\/1"[^>]*>Biscuit<\/a>/);
  assert.match(html, /Beagle mix · 2 yrs 2 mo · Medium · Male/);
  assert.match(html, /data-status="available"/);
  assert.match(html, /Listed 43 days ago/);
  assert.doesNotMatch(html, /vaccin|waiting the longest/i);
  assert.equal(count(html, /<a\b/), 1);
});

test("a pet without a photo gets a labelled placeholder instead of an image", () => {
  const html = renderToStaticMarkup(<PetCard pet={pet()} href="/pets/1" now={NOW} />);
  assert.doesNotMatch(html, /<img\b/);
  assert.match(html, /role="img" aria-label="Biscuit: no photo yet"/);
});

test("a pet with a photo renders an image with descriptive alt text", () => {
  const html = renderToStaticMarkup(
    <PetCard
      pet={pet({ primary_photo_url: "https://res.cloudinary.com/demo/image/upload/v1/a.jpg" })}
      href="/pets/1"
      now={NOW}
    />,
  );
  assert.match(html, /<img[^>]*alt="Biscuit, beagle mix"/);
  assert.match(
    html,
    /src="https:\/\/res\.cloudinary\.com\/demo\/image\/upload\/f_auto,q_auto,c_limit,w_\d+\/v1\/a\.jpg"/,
  );
  assert.match(html, /srcSet="[^"]*w_640[^"]*"/);
  assert.doesNotMatch(html, /no photo yet/);
});

test("the grid features the longest-listed pet once and lists every other pet once", () => {
  const pets = ["a", "b", "c", "d"].map((id, i) =>
    pet({ id, name: `Pet ${id.toUpperCase()}`, created_at: `2026-1${i}-01T00:00:00Z`.replace("1-", "1-") }),
  );
  pets[2] = { ...pets[2], created_at: "2026-01-01T00:00:00Z" };
  const html = renderToStaticMarkup(<PetGrid pets={pets} now={NOW} hrefFor={(p) => `/pets/${p.id}`} />);
  assert.equal(count(html, /data-featured="true"/), 1);
  assert.equal(count(html, /Featured pet/), 1);
  for (const p of pets) assert.equal(count(html, new RegExp(`href="/pets/${p.id}"`)), 1, p.id);
  const featured = html.slice(html.indexOf('data-featured="true"'));
  assert.match(featured.slice(0, featured.indexOf("</article>")), /Pet C/);
  assert.equal(count(html, /<li\b/), 4);
});

test("small pages have no featured pet", () => {
  const html = renderToStaticMarkup(
    <PetGrid pets={[pet({ id: "a" }), pet({ id: "b" })]} now={NOW} hrefFor={(p) => p.id} />,
  );
  assert.doesNotMatch(html, /Featured pet|data-featured/);
});

test("filter chips are links, the current choices are marked, and changing one resets the page", () => {
  const html = renderToStaticMarkup(<FilterBar filters={{ ...DEFAULT_FILTERS, species: "cat", page: 3 }} />);
  assert.match(link(html, "Cats"), /aria-current="true"/);
  assert.match(link(html, "Cats"), /href="\/pets\?species=cat"/);
  assert.match(link(html, "Small"), /href="\/pets\?species=cat&amp;size=small"/);
  assert.doesNotMatch(link(html, "Small"), /aria-current/);
  assert.match(link(html, "Clear filters"), /href="\/pets"/);
  assert.equal(count(html, /role="group"/), 4);
  assert.doesNotMatch(html, /Status|status=/);
  assert.match(html, /Filters<span[^>]*>1<\/span>/);
});

test("the age hint and clear link only appear when relevant", () => {
  const plain = renderToStaticMarkup(<FilterBar filters={DEFAULT_FILTERS} />);
  assert.doesNotMatch(plain, /Clear filters|age isn’t known/);
  const aged = renderToStaticMarkup(<FilterBar filters={{ ...DEFAULT_FILTERS, age: "senior" }} />);
  assert.match(aged, /age isn’t known/);
});

test("pagination is hidden for one page and disables the ends", () => {
  assert.equal(renderToStaticMarkup(<Pagination filters={DEFAULT_FILTERS} total={PAGE_SIZE} />), "");
  const first = renderToStaticMarkup(<Pagination filters={DEFAULT_FILTERS} total={PAGE_SIZE * 3} />);
  assert.match(first, /<span aria-disabled="true"[^>]*>← Previous<\/span>/);
  assert.match(first, /href="\/pets\?page=2"[^>]*>Next →/);
  assert.match(first, /Page 1 of 3/);
  const last = renderToStaticMarkup(<Pagination filters={{ ...DEFAULT_FILTERS, page: 3 }} total={PAGE_SIZE * 3} />);
  assert.match(last, /href="\/pets\?page=2"[^>]*>← Previous/);
  assert.match(last, /<span aria-disabled="true"[^>]*>Next →<\/span>/);
});

test("health section shows empty states when nothing is recorded", () => {
  const html = renderToStaticMarkup(
    <HealthSection pet={petDetail({ spay_neuter_status: "unknown" })} today="2026-12-14" />,
  );
  assert.match(html, /No vaccinations recorded yet/);
  assert.match(html, /No checkups recorded yet/);
  assert.match(html, /None recorded\./);
  assert.match(html, /Not scheduled/);
});

test("health section lists records and marks only overdue vaccinations", () => {
  const html = renderToStaticMarkup(
    <HealthSection
      today="2026-12-14"
      pet={petDetail({
        medical_conditions: "Mild arthritis",
        last_checkup_date: "2026-11-02",
        next_checkup_date: "2027-05-02",
        vaccinations: [
          {
            id: "v1",
            vaccine_name: "Rabies",
            administered_on: "2025-11-01",
            next_due_on: "2026-11-01",
            administered_by: "Dr Khan",
            created_at: "2025-11-01T00:00:00Z",
          },
          {
            id: "v2",
            vaccine_name: "DHPP",
            administered_on: "2026-06-01",
            next_due_on: "2027-06-01",
            administered_by: null,
            created_at: "2026-06-01T00:00:00Z",
          },
        ],
        health_checkups: [
          {
            id: "c1",
            checkup_date: "2026-11-02",
            vet_name: "Dr Khan",
            weight_kg: "12.40",
            vet_notes: "Healthy weight.",
            next_checkup_date: "2027-05-02",
            created_at: "2026-11-02T00:00:00Z",
          },
        ],
      })}
    />,
  );
  assert.equal(count(html, />Overdue</), 1);
  assert.match(html, /Given 1 Nov 2025 · by Dr Khan/);
  assert.match(html, /Vet: Dr Khan · Weight: 12.4 kg/);
  assert.match(html, /Healthy weight\./);
  assert.match(html, /Mild arthritis/);
  assert.match(html, /Neutered/);
});

test("a next checkup date in the past is marked overdue; today and later are not", () => {
  const render = (next: string) =>
    renderToStaticMarkup(<HealthSection pet={petDetail({ next_checkup_date: next })} today="2026-12-14" />);
  assert.equal(count(render("2026-12-13"), />Overdue</), 1);
  assert.equal(count(render("2026-12-14"), />Overdue</), 0);
  assert.equal(count(render("2027-01-01"), />Overdue</), 0);
});

test("filter chips grow to a 44px touch target below the navigation breakpoint", () => {
  const html = renderToStaticMarkup(<FilterBar filters={DEFAULT_FILTERS} />);
  const chips = html.match(/<a [^>]*href="\/pets[^"]*"[^>]*>/g) ?? [];
  assert.ok(chips.length > 10);
  for (const chip of chips) assert.match(chip, /max-nav:h-11/);
});
