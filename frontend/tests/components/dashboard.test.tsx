import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { AttentionList } from "@/components/shelter/dashboard/attention-list";
import { RecentApplications } from "@/components/shelter/dashboard/recent-applications";
import { StatGroup } from "@/components/shelter/dashboard/stat-group";
import type { ShelterAdoptionApplicationRead } from "@/lib/api/types";

test("stat group is a labelled description list; only highlighted stats are yellow", () => {
  const html = renderToStaticMarkup(
    <StatGroup
      title="Applications"
      stats={[
        { label: "Pending", value: 7, tone: "yellow", highlight: true },
        { label: "Approved", value: 0, tone: "sage" },
      ]}
    />,
  );
  assert.match(html, /<section aria-labelledby="stats-applications"/);
  assert.match(html, /<h2 id="stats-applications"[^>]*>Applications<\/h2>/);
  assert.match(html, /<dt[^>]*>Pending<\/dt><dd[^>]*>7<\/dd>/);
  assert.match(html, /<dt[^>]*>Approved<\/dt><dd[^>]*>0<\/dd>/);
  assert.equal(html.match(/bg-yellow/g)?.length, 1);
  assert.equal(html.match(/border-sage/g)?.length, 1);
});

test("attention list rows link to the pet's page with what is due and when", () => {
  const html = renderToStaticMarkup(
    <AttentionList
      today="2026-12-14"
      truncated={false}
      items={[
        {
          key: "a",
          petId: "p1",
          petName: "Juniper",
          kind: "vaccination",
          what: "Rabies vaccination",
          dueOn: "2026-12-02",
          overdue: true,
        },
        {
          key: "b",
          petId: "p2",
          petName: "Biscuit",
          kind: "checkup",
          what: "Checkup",
          dueOn: "2026-12-16",
          overdue: false,
        },
      ]}
    />,
  );
  assert.match(html, /href="\/shelter\/pets\/p1#health"/);
  assert.match(html, /data-status="overdue"/);
  assert.match(html, /Rabies vaccination<\/span> · Overdue by 12 days · was due 2 Dec 2026/);
  assert.match(html, /Upcoming/);
  assert.match(html, /Due in 2 days · 16 Dec 2026/);
  assert.equal(html.includes("Showing the most urgent 20"), false);
});

test("attention list: empty shows all caught up; truncation is explained", () => {
  assert.match(
    renderToStaticMarkup(<AttentionList items={[]} today="2026-12-14" truncated={false} />),
    /All caught up/,
  );
  assert.match(renderToStaticMarkup(<AttentionList items={[]} today="2026-12-14" truncated />), /most urgent 20/);
});

test("recent applications show status, pet, applicant and date, linking to that pet's applications for review", () => {
  const application = {
    id: "a1",
    pet: { id: "p1", name: "Miso", species: "cat", status: "available" },
    status: "pending",
    housing_type: "house",
    has_garden: null,
    other_pets: null,
    experience: null,
    message: null,
    city: null,
    contact_phone: null,
    decided_at: null,
    created_at: "2026-12-09T10:00:00Z",
    applicant: { id: "u1", display_name: "Amna Rafiq", email: "amna@example.com" },
    shelter_notes: "private",
  } satisfies ShelterAdoptionApplicationRead;
  const html = renderToStaticMarkup(<RecentApplications applications={[application]} />);
  assert.match(html, /data-status="pending"/);
  assert.match(html, /Miso/);
  assert.match(html, /Amna Rafiq · applied 9 Dec 2026/);
  const link = html.match(/<a [^>]*>/)?.[0] ?? "";
  assert.match(link, /href="\/shelter\/applications\?pet=p1"/);
  assert.match(link, /aria-label="Review applications for Miso"/);
  assert.equal(/amna@example\.com|private/.test(html), false);
  assert.match(renderToStaticMarkup(<RecentApplications applications={[]} />), /No applications yet/);
});
