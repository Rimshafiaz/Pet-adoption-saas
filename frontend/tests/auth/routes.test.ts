import assert from "node:assert/strict";
import { test } from "node:test";

import {
  applyHref,
  isAuthPage,
  isProtected,
  proxyDecision,
  requiredRoleFor,
  roleHome,
  underPrefix,
} from "@/lib/auth/routes";

test("protected areas match whole path segments only", () => {
  for (const path of ["/me", "/me/applications", "/onboarding", "/shelter", "/shelter/pets/1"])
    assert.equal(isProtected(path), true, path);
  for (const path of ["/", "/login", "/signup", "/pets", "/members", "/shelters", "/shelterx", "/onboardingx"]) {
    assert.equal(isProtected(path), false, path);
  }
  assert.equal(underPrefix("/me", "/me"), true);
  assert.equal(underPrefix("/mega", "/me"), false);
});

test("only the exact login and sign-up pages count as auth pages", () => {
  assert.equal(isAuthPage("/login"), true);
  assert.equal(isAuthPage("/signup"), true);
  assert.equal(isAuthPage("/login/help"), false);
  assert.equal(isAuthPage("/signups"), false);
});

test("the shelter area requires the shelter role; everything else has no role requirement", () => {
  assert.equal(requiredRoleFor("/shelter"), "shelter");
  assert.equal(requiredRoleFor("/shelter/pets"), "shelter");
  assert.equal(requiredRoleFor("/shelters"), null);
  assert.equal(requiredRoleFor("/me"), null);
  assert.equal(requiredRoleFor("/me/applications"), "adopter");
  assert.equal(requiredRoleFor("/me/favourites"), "adopter");
  assert.equal(requiredRoleFor("/me/adopted"), "adopter");
  assert.equal(requiredRoleFor("/me/adoptedx"), null);
  assert.equal(requiredRoleFor("/onboarding"), null);
});

test("each role has its own home", () => {
  assert.equal(roleHome("adopter"), "/pets");
  assert.equal(roleHome("shelter"), "/shelter");
});

test("signed-out visitors to protected pages go to login with the full return path", () => {
  assert.deepEqual(proxyDecision({ pathname: "/shelter", search: "", signedIn: false, next: null }), {
    action: "redirect",
    to: "/login?next=%2Fshelter",
  });
  assert.deepEqual(proxyDecision({ pathname: "/me", search: "?tab=a&b=1", signedIn: false, next: null }), {
    action: "redirect",
    to: "/login?next=%2Fme%3Ftab%3Da%26b%3D1",
  });
  assert.deepEqual(proxyDecision({ pathname: "/onboarding", search: "", signedIn: false, next: null }), {
    action: "redirect",
    to: "/login?next=%2Fonboarding",
  });
});

test("signed-out visitors to public and auth pages are let through", () => {
  for (const pathname of ["/", "/login", "/signup", "/pets", "/shelters"]) {
    assert.deepEqual(proxyDecision({ pathname, search: "", signedIn: false, next: null }), { action: "next" });
  }
});

test("signed-in visitors to login or sign-up are sent on, never to an unsafe next", () => {
  assert.deepEqual(proxyDecision({ pathname: "/login", search: "", signedIn: true, next: null }), {
    action: "redirect",
    to: "/me",
  });
  assert.deepEqual(proxyDecision({ pathname: "/signup", search: "", signedIn: true, next: "/shelter" }), {
    action: "redirect",
    to: "/shelter",
  });
  for (const next of ["//evil.example", "https://evil.example", "/\\evil.example", "javascript:alert(1)"]) {
    assert.deepEqual(
      proxyDecision({ pathname: "/login", search: "", signedIn: true, next }),
      { action: "redirect", to: "/me" },
      next,
    );
  }
});

test("signed-in visitors to protected and public pages are let through (the page decides by role)", () => {
  for (const pathname of ["/me", "/onboarding", "/shelter", "/", "/pets"]) {
    assert.deepEqual(proxyDecision({ pathname, search: "", signedIn: true, next: null }), { action: "next" });
  }
});

test("the apply page is protected for adopters only, and nothing else under /pets is", () => {
  for (const path of ["/pets/p1/apply", "/pets/p1/apply/"]) {
    assert.equal(isProtected(path), true, path);
    assert.equal(requiredRoleFor(path), "adopter", path);
  }
  for (const path of [
    "/pets",
    "/pets/p1",
    "/pets/apply",
    "/pets/p1/applyx",
    "/pets/p1/apply/more",
    "/pets/p1/x/apply",
  ]) {
    assert.equal(isProtected(path), false, path);
    assert.equal(requiredRoleFor(path), null, path);
  }
  assert.equal(applyHref("a b/c"), "/pets/a%20b%2Fc/apply");
});

test("signed-out visitors to the apply page go to login and come back to it", () => {
  assert.deepEqual(proxyDecision({ pathname: "/pets/p1/apply", search: "", signedIn: false, next: null }), {
    action: "redirect",
    to: "/login?next=%2Fpets%2Fp1%2Fapply",
  });
  assert.deepEqual(proxyDecision({ pathname: "/pets/p1", search: "", signedIn: false, next: null }), {
    action: "next",
  });
  assert.deepEqual(proxyDecision({ pathname: "/pets/p1/apply", search: "", signedIn: true, next: null }), {
    action: "next",
  });
});
