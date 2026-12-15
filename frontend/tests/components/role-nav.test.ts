import assert from "node:assert/strict";
import { test } from "node:test";

import { ADOPTER_LINKS, navFor, PUBLIC_LINKS } from "@/components/layout/account-chrome";
import type { AccountState } from "@/lib/account/guard";
import type { UserRead } from "@/lib/api/types";
import { homeAfterRegistration } from "@/lib/auth/routes";

const user = (role: UserRead["role"]): AccountState => ({
  status: "ready",
  user: { id: "u1", email: "a@example.com", display_name: "A", role, created_at: "2026-12-01T00:00:00Z", shelter: null } as UserRead,
});

test("adopters get Browse, Applications, Favourites and Adopted pets in the main navigation", () => {
  const nav = navFor(user("adopter"), true, null);
  assert.deepEqual(
    nav.links.map((link) => [link.href, link.label]),
    [
      ["/pets", "Browse pets"],
      ["/me/applications", "Applications"],
      ["/me/favourites", "Favourites"],
      ["/me/adopted", "Adopted pets"],
    ],
  );
  assert.equal(nav.links, ADOPTER_LINKS);
  assert.equal(nav.wide, true);
  assert.equal(nav.logOutTo, "/");
});

test("shelters keep their own navigation with the pending count and never see adopter links", () => {
  const nav = navFor(user("shelter"), true, 3);
  assert.deepEqual(
    nav.links.map((link) => link.label),
    ["Dashboard", "Pets", "Applications", "Browse pets"],
  );
  assert.equal(nav.links[2].count, 3);
  assert.ok(!nav.links.some((link) => link.href.startsWith("/me")));
  assert.equal(nav.logOutTo, "/login");
});

test("signed-out visitors see only Browse pets; signed-in visitors see no links until their role is known", () => {
  assert.equal(navFor({ status: "signed-out" }, false, null).links, PUBLIC_LINKS);
  assert.equal(navFor({ status: "loading" }, false, null).links, PUBLIC_LINKS);
  assert.equal(navFor({ status: "loading" }, null, null).links, PUBLIC_LINKS);
  assert.deepEqual(navFor({ status: "loading" }, true, null).links, []);
  assert.equal(navFor({ status: "needs-onboarding" }, true, null).links, PUBLIC_LINKS);
  assert.equal(navFor({ status: "error", message: "x" }, true, null).links, PUBLIC_LINKS);
});

test("after registration adopters go to Browse pets and shelters to their dashboard", () => {
  assert.equal(homeAfterRegistration("adopter"), "/pets");
  assert.equal(homeAfterRegistration("shelter"), "/shelter");
});
