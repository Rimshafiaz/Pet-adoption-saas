import assert from "node:assert/strict";
import { test } from "node:test";

import { ApiError } from "@/lib/api/request";
import { MAX_PHOTO_BYTES, photoErrorMessage, photoFileProblem } from "@/lib/shelter/photos";

test("photo files: JPEG, PNG and WebP up to 5 MB are accepted", () => {
  for (const type of ["image/jpeg", "image/png", "image/webp"]) {
    assert.equal(photoFileProblem({ type, size: 1000 }), null);
  }
  assert.equal(photoFileProblem({ type: "image/jpeg", size: MAX_PHOTO_BYTES }), null);
});

test("photo files: wrong types, empty files and files over 5 MB are rejected before upload", () => {
  for (const type of ["image/gif", "image/svg+xml", "application/pdf", "", "image/heic"]) {
    assert.match(photoFileProblem({ type, size: 1000 }) ?? "", /JPEG, PNG or WebP/);
  }
  assert.match(photoFileProblem({ type: "image/png", size: 0 }) ?? "", /empty/);
  assert.match(photoFileProblem({ type: "image/png", size: MAX_PHOTO_BYTES + 1 }) ?? "", /5 MB/);
});

test("photo API errors map to clear messages, and backend 409 messages are shown as sent", () => {
  assert.match(photoErrorMessage(new ApiError(413, "x")), /5 MB/);
  assert.match(photoErrorMessage(new ApiError(415, "x")), /JPEG, PNG or WebP/);
  assert.match(photoErrorMessage(new ApiError(502, "x")), /didn’t respond/);
  assert.match(photoErrorMessage(new ApiError(503, "x")), /aren’t available/);
  assert.match(photoErrorMessage(new ApiError(0, "x")), /reach the server/);
  assert.equal(
    photoErrorMessage(new ApiError(409, "Pet already has the maximum number of photos")),
    "Pet already has the maximum number of photos",
  );
  assert.match(photoErrorMessage(new Error("boom")), /Something went wrong/);
});
