import assert from "node:assert/strict";
import { test } from "node:test";

import { loginHref, safeNext } from "@/lib/auth/redirect";

test("same-site paths are kept, with their query and hash", () => {
  assert.equal(safeNext("/me"), "/me");
  assert.equal(safeNext("/pets?species=dog&offset=12"), "/pets?species=dog&offset=12");
  assert.equal(safeNext("/pets/abc#health"), "/pets/abc#health");
  assert.equal(safeNext("/shelter/pets/%2F%2Fx"), "/shelter/pets/%2F%2Fx");
});

test("dot segments are normalised", () => {
  assert.equal(safeNext("/a/../me"), "/me");
});

test("unsafe or malformed values fall back to the default", () => {
  const unsafe: unknown[] = [
    "//evil.example",
    "///evil.example",
    "/\\evil.example",
    "/\\/evil.example",
    "\\\\evil.example",
    "/\t/evil.example",
    "/\n/evil.example",
    "/\r/evil.example",
    "/\u0000",
    "/.//evil.example",
    "/..//evil.example",
    "https://evil.example/me",
    "http:/evil.example",
    "javascript:alert(1)",
    "evil.example",
    "me",
    " /me",
    "",
    undefined,
    null,
    42,
    ["/me"],
    { toString: () => "/me" },
  ];
  for (const value of unsafe) {
    assert.equal(safeNext(value), "/me", JSON.stringify(String(value)));
  }
});

test("a custom fallback is used for unsafe values only", () => {
  assert.equal(safeNext("//evil.example", "/"), "/");
  assert.equal(safeNext("/pets", "/"), "/pets");
});

test("loginHref encodes the return path", () => {
  assert.equal(loginHref("/me"), "/login?next=%2Fme");
  assert.equal(loginHref("/pets?species=dog&offset=12"), "/login?next=%2Fpets%3Fspecies%3Ddog%26offset%3D12");
  assert.equal(new URLSearchParams(loginHref("/pets?a=1&b=2").split("?")[1]).get("next"), "/pets?a=1&b=2");
});

test("loginHref never carries an unsafe return path", () => {
  assert.equal(loginHref("//evil.example"), "/login?next=%2Fme");
  assert.equal(loginHref("https://evil.example"), "/login?next=%2Fme");
});
