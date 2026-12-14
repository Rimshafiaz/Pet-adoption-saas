import assert from "node:assert/strict";
import { test } from "node:test";

import { createApi, createAuthedRequest } from "@/lib/api/client";

import { jsonResponse, mockFetch } from "../support/fetch";

const api = () => createApi(createAuthedRequest(async () => "tok"));

test("shelter pets list sends status and paging, and skips a missing status", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, { items: [], total: 0, limit: 20, offset: 0 }));
  await api().shelterPets({ status: "reserved", limit: 20, offset: 40 });
  await api().shelterPets({ status: null, limit: 20, offset: 0 });
  assert.match(calls[0].url, /\/shelter\/pets\?status=reserved&limit=20&offset=40$/);
  assert.match(calls[1].url, /\/shelter\/pets\?limit=20&offset=0$/);
  assert.equal(calls[0].headers.Authorization, "Bearer tok");
  assert.equal(calls[0].init.cache, "no-store");
});

test("pet create, update and archive use the right methods, paths and JSON bodies", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, {}));
  await api().createPet({ name: "Miso", species: "cat", sex: "female", size: "small" });
  await api().updatePet("p/1", { breed: null });
  await api().archivePet("p1");
  await api().shelterPet("p1");
  assert.deepEqual(
    calls.map((c) => [c.init.method ?? "GET", new URL(c.url).pathname]),
    [
      ["POST", "/pets"],
      ["PATCH", "/pets/p%2F1"],
      ["POST", "/pets/p1/archive"],
      ["GET", "/shelter/pets/p1"],
    ],
  );
  assert.deepEqual(JSON.parse(String(calls[1].init.body)), { breed: null });
  assert.equal(calls[0].headers["Content-Type"], "application/json");
});

test("photo upload sends multipart form data with the file under 'file' and no JSON content type", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(201, { id: "ph1" }));
  const file = new File([new Uint8Array([1, 2, 3])], "dog.png", { type: "image/png" });
  await api().uploadPhoto("p1", file);
  const body = calls[0].init.body;
  assert.ok(body instanceof FormData);
  assert.equal((body.get("file") as File).name, "dog.png");
  assert.equal("Content-Type" in calls[0].headers, false);
  assert.equal(calls[0].init.method, "POST");
  assert.equal(new URL(calls[0].url).pathname, "/pets/p1/photos");
});

test("photo delete returns nothing on 204, and set-primary posts to the primary path", async (t) => {
  const calls = mockFetch(t, (call) =>
    call.init.method === "DELETE" ? new Response(null, { status: 204 }) : jsonResponse(200, { id: "ph1" }),
  );
  assert.equal(await api().deletePhoto("p1", "ph1"), undefined);
  await api().setPrimaryPhoto("p1", "ph1");
  assert.equal(new URL(calls[0].url).pathname, "/pets/p1/photos/ph1");
  assert.equal(new URL(calls[1].url).pathname, "/pets/p1/photos/ph1/primary");
  assert.equal(calls[1].init.method, "POST");
});

test("dashboard is fetched fresh with the session token", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, {}));
  await api().shelterDashboard();
  assert.equal(new URL(calls[0].url).pathname, "/shelter/dashboard");
  assert.equal(calls[0].init.cache, "no-store");
  assert.equal(calls[0].headers.Authorization, "Bearer tok");
});

test("health record methods use the right methods, encoded paths and JSON bodies", async (t) => {
  const calls = mockFetch(t, (call) =>
    call.init.method === "DELETE" ? new Response(null, { status: 204 }) : jsonResponse(200, {}),
  );
  await api().addVaccination("p1", { vaccine_name: "Rabies", administered_on: "2026-01-10" });
  await api().updateVaccination("p1", "v/1", { next_due_on: null });
  assert.equal(await api().deleteVaccination("p1", "v1"), undefined);
  await api().addCheckup("p1", { checkup_date: "2026-11-01", weight_kg: "4.5" });
  await api().updateCheckup("p1", "c1", { vet_notes: null });
  await api().deleteCheckup("p 1", "c1");
  assert.deepEqual(
    calls.map((c) => [c.init.method, new URL(c.url).pathname]),
    [
      ["POST", "/pets/p1/vaccinations"],
      ["PATCH", "/pets/p1/vaccinations/v%2F1"],
      ["DELETE", "/pets/p1/vaccinations/v1"],
      ["POST", "/pets/p1/checkups"],
      ["PATCH", "/pets/p1/checkups/c1"],
      ["DELETE", "/pets/p%201/checkups/c1"],
    ],
  );
  assert.deepEqual(JSON.parse(String(calls[1].init.body)), { next_due_on: null });
  assert.deepEqual(JSON.parse(String(calls[3].init.body)), { checkup_date: "2026-11-01", weight_kg: "4.5" });
  assert.deepEqual(JSON.parse(String(calls[4].init.body)), { vet_notes: null });
  assert.equal(calls[2].init.body, undefined);
  assert.equal(calls[0].headers.Authorization, "Bearer tok");
});

test("adopter methods use the right methods, encoded paths, bodies and fresh reads", async (t) => {
  const calls = mockFetch(t, (call) =>
    ["PUT", "DELETE"].includes(String(call.init.method)) ? new Response(null, { status: 204 }) : jsonResponse(200, []),
  );
  await api().pet("p/1");
  await api().myApplications();
  await api().myFavourites();
  await api().myAdoptedPets();
  await api().apply("p 1", { housing_type: "house", has_garden: null });
  await api().withdrawApplication("a/1");
  assert.equal(await api().addFavourite("p1"), undefined);
  assert.equal(await api().removeFavourite("p1"), undefined);
  assert.deepEqual(
    calls.map((c) => [c.init.method ?? "GET", new URL(c.url).pathname]),
    [
      ["GET", "/pets/p%2F1"],
      ["GET", "/me/applications"],
      ["GET", "/me/favourites"],
      ["GET", "/me/adopted-pets"],
      ["POST", "/pets/p%201/applications"],
      ["POST", "/applications/a%2F1/withdraw"],
      ["PUT", "/pets/p1/favourite"],
      ["DELETE", "/pets/p1/favourite"],
    ],
  );
  for (const call of calls.slice(0, 4)) assert.equal(call.init.cache, "no-store");
  assert.deepEqual(JSON.parse(String(calls[4].init.body)), { housing_type: "house", has_garden: null });
  assert.equal(calls[5].init.body, undefined);
  assert.ok(calls.every((c) => c.headers.Authorization === "Bearer tok"));
});

test("shelter application methods: list query with filters, decisions with optional notes, mark adopted", async (t) => {
  const calls = mockFetch(t, () => jsonResponse(200, { items: [], total: 0, limit: 20, offset: 0 }));
  await api().shelterApplications({ status: "pending", pet_id: "p1", limit: 20, offset: 40 });
  await api().shelterApplications({ status: null, pet_id: null, limit: 1, offset: 0 });
  await api().approveApplication("a/1", { shelter_notes: "Lovely home" });
  await api().rejectApplication("a2");
  await api().markAdopted("p 1");
  const urls = calls.map((c) => new URL(c.url));
  assert.equal(urls[0].pathname, "/shelter/applications");
  assert.deepEqual(Object.fromEntries(urls[0].searchParams), {
    status: "pending",
    pet_id: "p1",
    limit: "20",
    offset: "40",
  });
  assert.deepEqual(Object.fromEntries(urls[1].searchParams), { limit: "1", offset: "0" });
  assert.equal(calls[0].init.cache, "no-store");
  assert.deepEqual(
    calls.slice(2).map((c, i) => [c.init.method, urls[i + 2].pathname]),
    [
      ["POST", "/applications/a%2F1/approve"],
      ["POST", "/applications/a2/reject"],
      ["POST", "/pets/p%201/mark-adopted"],
    ],
  );
  assert.deepEqual(JSON.parse(String(calls[2].init.body)), { shelter_notes: "Lovely home" });
  assert.equal(calls[3].init.body, undefined);
  assert.equal(calls[4].init.body, undefined);
});
