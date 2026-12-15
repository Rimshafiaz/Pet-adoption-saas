import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { shelterLinks } from "@/components/layout/account-chrome";
import { BackLink } from "@/components/ui/back-link";

test("shelter navigation lists the shelter pages plus Browse pets, with the dashboard matched exactly", () => {
  const links = shelterLinks(null);
  assert.deepEqual(
    links.map((link) => [link.href, link.label, Boolean(link.exact)]),
    [
      ["/shelter", "Dashboard", true],
      ["/shelter/pets", "Pets", false],
      ["/shelter/applications", "Applications", false],
      ["/pets", "Browse pets", false],
    ],
  );
  assert.ok(links.every((link) => link.count === undefined));
  assert.ok(!links.some((link) => link.href.startsWith("/me")));
});

test("the pending count appears only on Applications, and only when there are pending applications", () => {
  assert.ok(shelterLinks(0).every((link) => link.count === undefined));
  const applications = shelterLinks(4).find((link) => link.href === "/shelter/applications");
  assert.equal(applications?.count, 4);
  assert.equal(applications?.countLabel, "4 pending");
  assert.ok(shelterLinks(4).filter((link) => link.count !== undefined).length === 1);
});

test("back link renders a labelled arrow link to its target", () => {
  const html = renderToStaticMarkup(<BackLink href="/shelter/pets">Your pets</BackLink>);
  assert.match(html, /<a[^>]*href="\/shelter\/pets"[^>]*>←(?: |<!-- -->)+Your pets<\/a>/);
  assert.match(html, /min-h-11/);
});
