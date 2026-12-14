import assert from "node:assert/strict";
import { test } from "node:test";

import { favouriteAnnouncement, favouriteFailure, favouriteLabel, withFavourite } from "@/lib/adopter/favourites";
import { ApiError } from "@/lib/api/request";

test("withFavourite adds and removes without mutating, returning the same set when nothing changes", () => {
  const start: ReadonlySet<string> = new Set(["a"]);
  const added = withFavourite(start, "b", true);
  assert.deepEqual([...added].sort(), ["a", "b"]);
  assert.deepEqual([...start], ["a"]);
  assert.deepEqual([...withFavourite(added, "a", false)], ["b"]);
  assert.equal(withFavourite(start, "a", true), start);
  assert.equal(withFavourite(start, "z", false), start);
});

test("toggle failures: 401 signs out, onboarding 403 onboards, 404 means the pet is gone, others explain", () => {
  assert.deepEqual(favouriteFailure(new ApiError(401, "Not authenticated"), "Biscuit"), { kind: "signed-out" });
  assert.deepEqual(favouriteFailure(new ApiError(403, "Onboarding required"), "Biscuit"), { kind: "onboarding" });
  assert.deepEqual(favouriteFailure(new ApiError(404, "Pet not found"), "Biscuit"), {
    kind: "gone",
    message: "Biscuit is no longer available.",
  });
  assert.deepEqual(favouriteFailure(new ApiError(403, "Not enough permissions"), "Biscuit"), {
    kind: "message",
    message: "Couldn’t update Biscuit. Not enough permissions",
  });
  const offline = favouriteFailure(new ApiError(0, null, "down"), "Biscuit");
  assert.equal(offline.kind, "message");
  assert.match(
    offline.kind === "message" ? offline.message : "",
    /Couldn’t update Biscuit\. Couldn’t reach the server/,
  );
});

test("labels and announcements name the pet", () => {
  assert.equal(favouriteLabel("Biscuit"), "Save Biscuit to favourites");
  assert.equal(favouriteAnnouncement("Biscuit", true), "Biscuit saved to your favourites.");
  assert.equal(favouriteAnnouncement("Biscuit", false), "Biscuit removed from your favourites.");
});
