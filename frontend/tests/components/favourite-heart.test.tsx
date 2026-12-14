import assert from "node:assert/strict";
import { test } from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { FavouritesContext } from "@/components/adopter/favourites-provider";
import { PetCard } from "@/components/pets/pet-card";

import { pet } from "../support/pets";

const NOW = new Date("2026-12-14T12:00:00Z");
const value = (ids: string[], pending: string[] = [], error: { petId: string; message: string } | null = null) => ({
  ids: new Set(ids),
  pending: new Set(pending),
  error,
  toggle: () => {},
});

test("no heart and no placeholder without a ready adopter's favourites (signed out, shelter, loading)", () => {
  const html = renderToStaticMarkup(<PetCard pet={pet()} href="/pets/1" now={NOW} />);
  assert.doesNotMatch(html, /<button/);
  assert.doesNotMatch(html, /favourites/);
});

test("adopters get a labelled toggle reflecting saved state, placed above the card link", () => {
  const item = pet();
  const render = (v: ReturnType<typeof value>) =>
    renderToStaticMarkup(
      <FavouritesContext value={v}>
        <PetCard pet={item} href="/pets/1" now={NOW} />
      </FavouritesContext>,
    );
  const off = render(value([]));
  assert.match(off, new RegExp(`aria-label="Save ${item.name} to favourites"`));
  assert.match(off, /aria-pressed="false"/);
  assert.match(off, /class="absolute top-2\.5 right-2\.5 z-10/);
  assert.ok(off.indexOf("<button") < off.indexOf("<a "), "heart is outside the card link");
  const on = render(value([item.id]));
  assert.match(on, /aria-pressed="true"/);
  assert.match(on, /fill="currentColor"/);
  const buttonOf = (html: string) => html.match(/<button[^>]*>/)?.[0] ?? "";
  assert.match(buttonOf(on), /text-coral-ink/);
  assert.doesNotMatch(buttonOf(on), /\btext-ink\b/);
  assert.match(buttonOf(off), /\btext-ink\b/);
  assert.doesNotMatch(buttonOf(off), /coral/);
  const busy = render(value([item.id], [item.id]));
  assert.match(busy, /aria-disabled="true"/);
  const failed = render(value([], [], { petId: item.id, message: `${item.name} is no longer available.` }));
  assert.match(failed, /role="alert"[^>]*>[^<]*is no longer available\./);
  assert.doesNotMatch(render(value([], [], { petId: "other", message: "x" })), /role="alert"/);
});
