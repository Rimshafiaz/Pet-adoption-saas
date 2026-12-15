"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { PetTable } from "@/components/shelter/pet-table";
import { chipClasses } from "@/components/ui/chip";
import { ButtonLink, buttonClasses } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingState, PageHeading } from "@/components/ui/states";
import { statusLabel } from "@/components/ui/status-pill";
import { api } from "@/lib/api/client";
import { cx } from "@/lib/cx";
import type { PetListResponse } from "@/lib/api/types";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import {
  classifyRequestError,
  parseShelterPage,
  parseShelterStatus,
  SHELTER_PAGE_SIZE,
  SHELTER_STATUSES,
  shelterPetsHref,
  type ShelterStatusFilter,
} from "@/lib/shelter/requests";

async function fetchPetPage(status: ShelterStatusFilter, requestedPage: number): Promise<PetListResponse> {
  const query = (page: number) => ({ status, limit: SHELTER_PAGE_SIZE, offset: (page - 1) * SHELTER_PAGE_SIZE });
  const data = await api.shelterPets(query(requestedPage));
  const last = Math.max(1, Math.ceil(data.total / SHELTER_PAGE_SIZE));
  if (data.items.length === 0 && data.total > 0 && requestedPage > last) return api.shelterPets(query(last));
  return data;
}

type State = { kind: "loading" } | { kind: "error"; message: string } | { kind: "ready"; data: PetListResponse };

function PetList() {
  const params = useSearchParams();
  const status = parseShelterStatus(params.get("status"));
  const requestedPage = parseShelterPage(params.get("page"));
  return <PetListFor key={`${status}-${requestedPage}`} status={status} requestedPage={requestedPage} />;
}

function PetListFor({ status, requestedPage }: { status: ShelterStatusFilter; requestedPage: number }) {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    fetchPetPage(status, requestedPage).then(
      (data) => {
        if (active) setState({ kind: "ready", data });
      },
      (error: unknown) => {
        if (!active) return;
        const failure = classifyRequestError(error);
        if (failure.kind === "signed-out") return reloadAt(loginHref(shelterPetsHref(status, requestedPage)));
        if (failure.kind === "onboarding") return reloadAt("/onboarding");
        setState({
          kind: "error",
          message: failure.kind === "message" ? failure.message : "Your pets couldn’t be loaded.",
        });
      },
    );
    return () => {
      active = false;
    };
  }, [status, requestedPage, attempt]);

  const tabs: { label: string; value: ShelterStatusFilter }[] = [
    { label: "All", value: null },
    ...SHELTER_STATUSES.map((value) => ({ label: statusLabel(value), value })),
  ];

  return (
    <>
      <nav aria-label="Filter by status" className="mb-6">
        <ul role="list" className="m-0 flex list-none flex-wrap gap-2 p-0">
          {tabs.map((tab) => (
            <li key={tab.label}>
              <Link
                href={shelterPetsHref(tab.value)}
                aria-current={tab.value === status ? "page" : undefined}
                className={cx(chipClasses(tab.value === status, "large"), "max-nav:h-11")}
              >
                {tab.label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      {state.kind === "loading" && <LoadingState label="Loading your pets…" />}
      {state.kind === "error" && (
        <ErrorState
          title="Couldn’t load your pets"
          message={state.message}
          onRetry={() => {
            setState({ kind: "loading" });
            setAttempt((count) => count + 1);
          }}
        />
      )}
      {state.kind === "ready" && <Results data={state.data} status={status} />}
    </>
  );
}

function Results({ data, status }: { data: PetListResponse; status: ShelterStatusFilter }) {
  const page = Math.floor(data.offset / SHELTER_PAGE_SIZE) + 1;
  const pages = Math.max(1, Math.ceil(data.total / SHELTER_PAGE_SIZE));
  if (data.items.length === 0) {
    return status ? (
      <EmptyState title={`No ${statusLabel(status).toLowerCase()} pets`}>Try another status.</EmptyState>
    ) : (
      <EmptyState
        title="No pets yet"
        action={
          <ButtonLink href="/shelter/pets/new" variant="primary">
            Add your first pet
          </ButtonLink>
        }
      >
        Add a pet to start receiving applications.
      </EmptyState>
    );
  }
  const disabled = `${buttonClasses()} pointer-events-none opacity-40`;
  return (
    <>
      <p role="status" className="m-0 mb-3 text-meta font-bold text-ink-2">
        {data.total} {data.total === 1 ? "pet" : "pets"}
      </p>
      <PetTable pets={data.items} />
      {pages > 1 && (
        <nav aria-label="Pagination" className="mt-6 flex flex-wrap items-center justify-between gap-3">
          {page > 1 ? (
            <Link href={shelterPetsHref(status, page - 1)} className={buttonClasses()}>
              ← Previous
            </Link>
          ) : (
            <span aria-disabled="true" className={disabled}>
              ← Previous
            </span>
          )}
          <p className="m-0 font-bold">
            Page {page} of {pages}
          </p>
          {page < pages ? (
            <Link href={shelterPetsHref(status, page + 1)} className={buttonClasses()}>
              Next →
            </Link>
          ) : (
            <span aria-disabled="true" className={disabled}>
              Next →
            </span>
          )}
        </nav>
      )}
    </>
  );
}

export default function ShelterPetsPage() {
  return (
    <>
      <PageHeading title="Your pets">
        <ButtonLink href="/shelter/pets/new" variant="primary" size="lg" className="ml-auto">
          Add pet
        </ButtonLink>
      </PageHeading>
      <Suspense fallback={<LoadingState label="Loading your pets…" />}>
        <PetList />
      </Suspense>
    </>
  );
}
