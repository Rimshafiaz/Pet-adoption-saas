import type { Metadata } from "next";
import { Suspense } from "react";

import { FavouritesProvider } from "@/components/adopter/favourites-provider";
import { FilterBar } from "@/components/pets/filter-bar";
import { Pagination } from "@/components/pets/pagination";
import { PetGrid } from "@/components/pets/pet-grid";
import { PetGridSkeleton } from "@/components/pets/skeletons";
import { ButtonLink } from "@/components/ui/button";
import { EmptyState, PageHeading } from "@/components/ui/states";
import { AccountProvider } from "@/lib/account/account-context";
import type { PetRead } from "@/lib/api/types";
import { getPets } from "@/lib/pets/api";
import { activeFilterCount, browseHref, DEFAULT_FILTERS, pageCount, parseFilters } from "@/lib/pets/filters";
import { detailHref, resultSummary } from "@/lib/pets/links";

export const metadata: Metadata = { title: "Browse pets" };

async function BrowseResults({ searchParams }: { searchParams: PageProps<"/pets">["searchParams"] }) {
  const requested = parseFilters(await searchParams);
  let filters = requested;
  let data = await getPets(filters);
  const last = pageCount(data.total);
  if (data.items.length === 0 && data.total > 0 && filters.page > last) {
    filters = { ...filters, page: last };
    data = await getPets(filters);
  }
  const now = new Date();
  return (
    <>
      <FilterBar filters={filters} />
      <p role="status" className="m-0 mb-4 font-bold text-ink-2">
        {resultSummary(data.total, filters.status)}
      </p>
      {data.items.length === 0 ? (
        <EmptyState
          title={activeFilterCount(filters) > 0 ? "No pets match these filters" : "No pets listed yet"}
          action={
            activeFilterCount(filters) > 0 ? (
              <ButtonLink href={browseHref(DEFAULT_FILTERS)} variant="primary">
                Clear filters
              </ButtonLink>
            ) : undefined
          }
        >
          Try a different combination, or check back soon: shelters add new pets regularly.
        </EmptyState>
      ) : (
        <AccountProvider>
          <FavouritesProvider>
            <PetGrid pets={data.items} now={now} hrefFor={(pet: PetRead) => detailHref(pet.id, filters)} />
          </FavouritesProvider>
        </AccountProvider>
      )}
      <Pagination filters={filters} total={data.total} />
    </>
  );
}

export default function PetsPage({ searchParams }: PageProps<"/pets">) {
  return (
    <>
      <PageHeading title="Browse pets" />
      <Suspense fallback={<PetGridSkeleton />}>
        <BrowseResults searchParams={searchParams} />
      </Suspense>
    </>
  );
}
