import assert from "node:assert/strict";
import { test } from "node:test";

import { ApiError, apiRequest } from "@/lib/api/request";

test("tests cannot reach the network unless a test installs a fake fetch", async () => {
  await assert.rejects(fetch("https://example.com"), /Network access is disabled in tests/);
});

test("an API call without a fake fetch fails instead of contacting a server", async () => {
  await assert.rejects(apiRequest("/me"), (e: unknown) => !(e instanceof ApiError) && /Network access is disabled/.test(String(e)));
});

test("tests run against placeholder URLs, never the developer's environment", () => {
  assert.equal(process.env.NEXT_PUBLIC_API_URL, "http://api.invalid");
  assert.equal(process.env.NEXT_PUBLIC_SUPABASE_URL, "https://supabase.invalid");
});
