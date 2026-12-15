"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";

import { ApplicationCard, type ReviewOutcome } from "@/components/shelter/application-card";
import { buttonClasses } from "@/components/ui/button";
import { chipClasses } from "@/components/ui/chip";
import { EmptyState, ErrorState, LoadingState, PageHeading } from "@/components/ui/states";
import { statusLabel } from "@/components/ui/status-pill";
import { api } from "@/lib/api/client";
import type { ShelterAdoptionApplicationList } from "@/lib/api/types";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import { cx } from "@/lib/cx";
import {
  APPLICATION_PAGE_SIZE,
  APPLICATION_STATUSES,
  applicationsHref,
  parseApplicationStatus,
  parsePetFilter,
  type ApplicationStatusFilter,
} from "@/lib/shelter/applications";
import { usePendingCount } from "@/lib/shelter/pending-count";
import { classifyRequestError, parseShelterPage } from "@/lib/shelter/requests";

type State =
  { kind: "loading" } | { kind: "error"; message: string } | { kind: "ready"; data: ShelterAdoptionApplicationList };

async function fetchPage(status: ApplicationStatusFilter, pet: string | null, requested: number) {
  const query = (page: number) => ({
    status,
    pet_id: pet,
    limit: APPLICATION_PAGE_SIZE,
    offset: (page - 1) * APPLICATION_PAGE_SIZE,
  });
  const data = await api.shelterApplications(query(requested));
  const last = Math.max(1, Math.ceil(data.total / APPLICATION_PAGE_SIZE));
  if (data.items.length === 0 && data.total > 0 && requested > last) return api.shelterApplications(query(last));
  return data;
}

function Review() {
  const params = useSearchParams();
  const status = parseApplicationStatus(params.get("status"));
  const pet = parsePetFilter(params.get("pet"));
  const page = parseShelterPage(params.get("page"));
  return <ReviewFor key={`${status}-${pet}-${page}`} status={status} pet={pet} page={page} />;
}

function ReviewFor({ status, pet, page }: { status: ApplicationStatusFilter; pet: string | null; page: number }) {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [version, setVersion] = useState(0);
  const [outcome, setOutcome] = useState<ReviewOutcome | null>(null);
  const noticeRef = useRef<HTMLParagraphElement>(null);
  const { refresh: refreshCount } = usePendingCount();
  const here = applicationsHref({ status, pet, page });

  useEffect(() => {
    let active = true;
    fetchPage(status, pet, page).then(
      (data) => {
        if (active) setState({ kind: "ready", data });
      },
      (error: unknown) => {
        if (!active) return;
        const failure = classifyRequestError(error);
        if (failure.kind === "signed-out") return reloadAt(loginHref(here));
        if (failure.kind === "onboarding") return reloadAt("/onboarding");
        setState({
          kind: "error",
          message: failure.kind === "message" ? failure.message : "Applications couldn’t be loaded.",
        });
      },
    );
    return () => {
      active = false;
    };
  }, [status, pet, page, version, here]);

  useEffect(() => {
    if (outcome) noticeRef.current?.focus();
  }, [outcome]);

  const refresh = useCallback(() => {
    setVersion((value) => value + 1);
    refreshCount();
  }, [refreshCount]);

  const tabs: { label: string; value: ApplicationStatusFilter }[] = [
    { label: "All", value: null },
    ...APPLICATION_STATUSES.map((value) => ({ label: statusLabel(value), value })),
  ];
  const petName = state.kind === "ready" ? state.data.items[0]?.pet.name : undefined;

  return (
    <>
      <nav aria-label="Filter by status" className="mb-6">
        <ul role="list" className="m-0 flex list-none flex-wrap gap-2 p-0">
          {tabs.map((tab) => (
            <li key={tab.label}>
              <Link
                href={applicationsHref({ status: tab.value, pet })}
                aria-current={tab.value === status ? "page" : undefined}
                className={cx(chipClasses(tab.value === status, "large"), "max-nav:h-11")}
              >
                {tab.label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      {pet && (
        <p className="m-0 mb-4 flex flex-wrap items-center gap-x-3 rounded-control bg-yellow-tint px-4 py-2 font-bold [overflow-wrap:anywhere]">
          <span>Showing applications for {petName ?? "one pet"}</span>
          <Link
            href={applicationsHref({ status })}
            className="inline-flex min-h-11 items-center text-small font-extrabold underline decoration-2 underline-offset-4 hover:decoration-coral"
          >
            Show all pets
          </Link>
        </p>
      )}
      {outcome && (
        <p
          ref={noticeRef}
          tabIndex={-1}
          role={outcome.tone}
          className={cx(
            "m-0 mb-4 rounded-control px-4 py-3 font-bold focus-visible:shadow-focus-ring focus-visible:outline-none",
            outcome.tone === "alert" ? "bg-red-tint text-small text-red" : "bg-sage/40",
          )}
        >
          {outcome.text}
        </p>
      )}
      {state.kind === "loading" && <LoadingState label="Loading applications…" />}
      {state.kind === "error" && (
        <ErrorState
          title="Couldn’t load applications"
          message={state.message}
          onRetry={() => {
            setState({ kind: "loading" });
            setVersion((value) => value + 1);
          }}
        />
      )}
      {state.kind === "ready" && (
        <Results
          data={state.data}
          status={status}
          pet={pet}
          returnTo={here}
          onChanged={(next) => {
            setOutcome(next);
            refresh();
          }}
        />
      )}
    </>
  );
}

function Results({
  data,
  status,
  pet,
  returnTo,
  onChanged,
}: {
  data: ShelterAdoptionApplicationList;
  status: ApplicationStatusFilter;
  pet: string | null;
  returnTo: string;
  onChanged: (outcome: ReviewOutcome) => void;
}) {
  const page = Math.floor(data.offset / APPLICATION_PAGE_SIZE) + 1;
  const pages = Math.max(1, Math.ceil(data.total / APPLICATION_PAGE_SIZE));
  if (data.items.length === 0) {
    return (
      <EmptyState title={status ? `No ${statusLabel(status).toLowerCase()} applications` : "No applications yet"}>
        {status || pet ? "Try another filter." : "Applications from adopters will appear here."}
      </EmptyState>
    );
  }
  const disabled = `${buttonClasses()} pointer-events-none opacity-40`;
  return (
    <>
      <p className="m-0 mb-3 text-meta font-bold text-ink-2">
        {data.total} {data.total === 1 ? "application" : "applications"}
      </p>
      <div className="grid max-w-5xl items-start gap-4 min-[110rem]:max-w-none min-[110rem]:grid-cols-2">
        {data.items.map((application) => (
          <ApplicationCard key={application.id} application={application} returnTo={returnTo} onChanged={onChanged} />
        ))}
      </div>
      {pages > 1 && (
        <nav aria-label="Pagination" className="mt-6 flex max-w-5xl flex-wrap items-center justify-between gap-3">
          {page > 1 ? (
            <Link href={applicationsHref({ status, pet, page: page - 1 })} className={buttonClasses()}>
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
            <Link href={applicationsHref({ status, pet, page: page + 1 })} className={buttonClasses()}>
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

export default function ShelterApplicationsPage() {
  return (
    <>
      <PageHeading title="Applications" />
      <Suspense fallback={<LoadingState label="Loading applications…" />}>
        <Review />
      </Suspense>
    </>
  );
}
