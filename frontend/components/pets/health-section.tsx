import type { CheckupRead, PetDetail, VaccinationRead } from "@/lib/api/types";
import { formatDate, formatWeight, spayNeuterLabel } from "@/lib/pets/format";
import { overdueVaccinationIds } from "@/lib/pets/health";

function SectionTitle({ id, children }: { id: string; children: string }) {
  return (
    <h3 id={id} className="m-0 mb-3 font-display text-subsection font-extrabold tracking-[-0.02em]">
      {children}
    </h3>
  );
}

function OverdueBadge() {
  return <span className="rounded-full bg-rose px-2 py-0.5 text-label font-extrabold text-ink">Overdue</span>;
}

function Summary({ pet, today }: { pet: PetDetail; today: string }) {
  const checkupOverdue = pet.next_checkup_date !== null && pet.next_checkup_date < today;
  const items: [string, string, boolean][] = [
    ["Spay/neuter", spayNeuterLabel(pet.spay_neuter_status, pet.sex), false],
    ["Last checkup", pet.last_checkup_date ? formatDate(pet.last_checkup_date) : "None recorded", false],
    ["Next checkup", pet.next_checkup_date ? formatDate(pet.next_checkup_date) : "Not scheduled", checkupOverdue],
  ];
  return (
    <dl className="m-0 grid grid-cols-[repeat(auto-fit,minmax(min(100%,10rem),1fr))] gap-3">
      {items.map(([term, value, overdue]) => (
        <div key={term} className="rounded-control bg-sand px-4 py-3">
          <dt className="text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase">{term}</dt>
          <dd className="m-0 mt-1 flex flex-wrap items-center gap-2 text-lead font-bold">
            {value}
            {overdue && <OverdueBadge />}
          </dd>
        </div>
      ))}
    </dl>
  );
}

function Vaccinations({ records, today }: { records: VaccinationRead[]; today: string }) {
  if (records.length === 0) return <p className="m-0 text-ink-2">No vaccinations recorded yet.</p>;
  const overdue = overdueVaccinationIds(records, today);
  return (
    <ul role="list" className="m-0 list-none divide-y divide-rule p-0">
      {records.map((record) => (
        <li key={record.id} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 py-3">
          <div className="min-w-0">
            <p className="m-0 text-lead font-bold [overflow-wrap:anywhere]">{record.vaccine_name}</p>
            <p className="m-0 text-meta text-ink-2">
              Given {formatDate(record.administered_on)}
              {record.administered_by && <> · by {record.administered_by}</>}
            </p>
          </div>
          {record.next_due_on && (
            <p className="m-0 flex items-center gap-2 text-meta font-semibold">
              Next due {formatDate(record.next_due_on)}
              {overdue.has(record.id) && <OverdueBadge />}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}

function Checkups({ records }: { records: CheckupRead[] }) {
  if (records.length === 0) return <p className="m-0 text-ink-2">No checkups recorded yet.</p>;
  return (
    <ul role="list" className="m-0 list-none divide-y divide-rule p-0">
      {records.map((record) => {
        const weight = formatWeight(record.weight_kg);
        const details = [record.vet_name && `Vet: ${record.vet_name}`, weight && `Weight: ${weight}`].filter(Boolean);
        return (
          <li key={record.id} className="py-3">
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <p className="m-0 text-lead font-bold">{formatDate(record.checkup_date)}</p>
              {record.next_checkup_date && (
                <p className="m-0 text-meta font-semibold">Next {formatDate(record.next_checkup_date)}</p>
              )}
            </div>
            {details.length > 0 && <p className="m-0 text-meta text-ink-2">{details.join(" · ")}</p>}
            {record.vet_notes && <p className="m-0 mt-1 text-meta [overflow-wrap:anywhere]">{record.vet_notes}</p>}
          </li>
        );
      })}
    </ul>
  );
}

export function HealthSection({ pet, today }: { pet: PetDetail; today: string }) {
  return (
    <section
      aria-labelledby="health-title"
      className="grid gap-6 rounded-card bg-paper p-[clamp(1rem,0.6rem+1.5vw,1.5rem)]"
    >
      <h2
        id="health-title"
        className="m-0 font-display text-section font-extrabold tracking-[-0.03em]"
      >
        Health
      </h2>
      <Summary pet={pet} today={today} />
      <div>
        <SectionTitle id="conditions-title">Medical conditions</SectionTitle>
        <p className="m-0 text-lead whitespace-pre-line [overflow-wrap:anywhere]">
          {pet.medical_conditions?.trim() || <span className="text-ink-2">None recorded.</span>}
        </p>
      </div>
      <div>
        <SectionTitle id="vaccinations-title">Vaccinations</SectionTitle>
        <Vaccinations records={pet.vaccinations} today={today} />
      </div>
      <div>
        <SectionTitle id="checkups-title">Checkups</SectionTitle>
        <Checkups records={pet.health_checkups} />
      </div>
    </section>
  );
}
