"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { AttentionList } from "@/components/shelter/dashboard/attention-list";
import { RecentApplications } from "@/components/shelter/dashboard/recent-applications";
import { StatGroup } from "@/components/shelter/dashboard/stat-group";
import { ButtonLink } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingState, PageHeading } from "@/components/ui/states";
import { useReadyUser } from "@/lib/account/account-context";
import { shelterProfileIncomplete } from "@/lib/account/shelter-profile";
import { api } from "@/lib/api/client";
import type { ShelterDashboard } from "@/lib/api/types";
import { loginHref } from "@/lib/auth/redirect";
import { reloadAt } from "@/lib/auth/sign-out";
import { todayUtc } from "@/lib/pets/health";
import { attentionItems, inCare, petTotal } from "@/lib/shelter/dashboard";
import { classifyRequestError } from "@/lib/shelter/requests";

const ALERT_LIMIT = 20;

type State =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; dashboard: ShelterDashboard; today: string };

export default function ShelterDashboardPage() {
  const user = useReadyUser();
  const [state, setState] = useState<State>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    api.shelterDashboard().then(
      (dashboard) => {
        if (active) setState({ kind: "ready", dashboard, today: todayUtc(new Date()) });
      },
      (error: unknown) => {
        if (!active) return;
        const failure = classifyRequestError(error);
        if (failure.kind === "signed-out") return reloadAt(loginHref("/shelter"));
        if (failure.kind === "onboarding") return reloadAt("/onboarding");
        setState({
          kind: "error",
          message: failure.kind === "message" ? failure.message : "The dashboard couldn’t be loaded.",
        });
      },
    );
    return () => {
      active = false;
    };
  }, [attempt]);

  return (
    <>
      <PageHeading title={user.display_name}>
        <ButtonLink href="/shelter/pets/new" variant="primary" size="lg" className="ml-auto max-sm:ml-0 max-sm:h-10 max-sm:px-5 max-sm:text-meta">
          Add pet
        </ButtonLink>
      </PageHeading>
      {shelterProfileIncomplete(user.shelter) && (
        <p className="m-0 mb-6 flex flex-wrap items-center gap-x-3 gap-y-1 rounded-control bg-yellow-tint px-4 py-3 text-small text-ink">
          <span>
            <strong>Complete your shelter details.</strong> Adopters need your address, phone and email to reach you.
          </span>
          <Link href="/me" className="font-bold text-ink underline underline-offset-2">
            Add details
          </Link>
        </p>
      )}
      {state.kind === "loading" && <LoadingState label="Loading your dashboard…" />}
      {state.kind === "error" && (
        <ErrorState
          title="Couldn’t load your dashboard"
          message={state.message}
          onRetry={() => {
            setState({ kind: "loading" });
            setAttempt((count) => count + 1);
          }}
        />
      )}
      {state.kind === "ready" && (
        <Dashboard dashboard={state.dashboard} today={state.today} city={user.shelter?.city} />
      )}
    </>
  );
}

function Dashboard({ dashboard, today, city }: { dashboard: ShelterDashboard; today: string; city?: string }) {
  const items = attentionItems(dashboard, today);
  const summary = [
    city,
    `${inCare(dashboard)} in care`,
    `${items.length} ${items.length === 1 ? "needs" : "need"} attention`,
  ]
    .filter(Boolean)
    .join(" · ");
  if (petTotal(dashboard) === 0) {
    return (
      <>
        {city && <p className="m-0 -mt-3 mb-6 text-lead text-ink-2">{city}</p>}
        <EmptyState
          title="Add your first pet"
          action={
            <ButtonLink href="/shelter/pets/new" variant="primary">
              Add a pet
            </ButtonLink>
          }
        >
          Your dashboard fills in as you list pets, record their health and receive applications.
        </EmptyState>
      </>
    );
  }
  const { pets, applications } = dashboard;
  return (
    <div className="grid gap-[clamp(2.25rem,1.5rem+2vw,3.5rem)]">
      <p className="m-0 -mt-3 text-lead text-ink-2">{summary}</p>
      <div className="grid gap-[clamp(1.75rem,1.25rem+1.5vw,2.5rem)]">
        <StatGroup
          title="Pets"
          stats={[
            { label: "Available", value: pets.available, tone: "sage" },
            { label: "Reserved", value: pets.reserved, tone: "yellow" },
            { label: "Adopted", value: pets.adopted, tone: "sky" },
            { label: "Archived", value: pets.archived, tone: "sand" },
          ]}
        />
        <StatGroup
          title="Applications"
          stats={[
            { label: "Pending", value: applications.pending, tone: "yellow", highlight: applications.pending > 0 },
            { label: "Approved", value: applications.approved, tone: "sage" },
            { label: "Adopted", value: applications.adopted, tone: "sky" },
            { label: "Rejected", value: applications.rejected, tone: "rose" },
            { label: "Withdrawn", value: applications.withdrawn, tone: "sand" },
          ]}
        />
      </div>
      <div className="grid items-start gap-[clamp(2.25rem,1.5rem+2vw,3.5rem)] min-[80rem]:grid-cols-2 min-[80rem]:gap-10">
        <AttentionList
          items={items}
          today={today}
          truncated={
            dashboard.upcoming_checkups.length >= ALERT_LIMIT || dashboard.overdue_vaccinations.length >= ALERT_LIMIT
          }
        />
        <RecentApplications applications={dashboard.recent_applications} />
      </div>
    </div>
  );
}
