"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";

import { FormErrorList } from "@/components/account/profile-fields";
import { Button } from "@/components/ui/button";
import type { CheckupRead, PetDetail, VaccinationRead } from "@/lib/api/types";
import { emptyFormErrors, hasFormErrors, type FormErrors } from "@/lib/api/validation";
import { formatDate, formatWeight } from "@/lib/pets/format";
import { overdueVaccinationIds, todayUtc } from "@/lib/pets/health";
import {
  EMPTY_CHECKUP,
  EMPTY_VACCINATION,
  GONE_MESSAGE,
  LOCKED_MESSAGE,
  buildCheckupCreate,
  buildCheckupUpdate,
  buildVaccinationCreate,
  buildVaccinationUpdate,
  checkupValuesFrom,
  checkupValuesFromRecord,
  healthFailure,
  validateCheckup,
  validateVaccination,
  vaccinationValuesFrom,
  vaccinationValuesFromRecord,
  type HealthFailure,
} from "@/lib/shelter/health-form";

import { CheckupFields, VaccinationFields } from "./health-record-fields";

export type HealthActions = {
  addVaccination: (body: ReturnType<typeof buildVaccinationCreate>) => Promise<void>;
  updateVaccination: (id: string, body: ReturnType<typeof buildVaccinationUpdate>) => Promise<void>;
  deleteVaccination: (id: string) => Promise<void>;
  addCheckup: (body: ReturnType<typeof buildCheckupCreate>) => Promise<void>;
  updateCheckup: (id: string, body: ReturnType<typeof buildCheckupUpdate>) => Promise<void>;
  deleteCheckup: (id: string) => Promise<void>;
};

type Kind = "vaccination" | "checkup";
type Open = { kind: Kind; id: string } | null;
type Notice = { tone: "status" | "alert"; text: string } | null;

const NOUN: Record<Kind, string> = { vaccination: "Vaccination", checkup: "Checkup" };

const SUBHEADING = "m-0 font-display text-subsection font-extrabold tracking-[-0.02em] focus:outline-none";

function OverdueBadge() {
  return <span className="rounded-full bg-rose px-2 py-0.5 text-label font-extrabold text-ink">Overdue</span>;
}

function RecordEditor({
  title,
  submitLabel,
  onCancel,
  onSubmit,
  children,
}: {
  title: string;
  submitLabel: string;
  onCancel: () => void;
  onSubmit: (form: FormData) => Promise<FormErrors | "no-changes" | null>;
  children: (errors: FormErrors, disabled: boolean) => ReactNode;
}) {
  const [errors, setErrors] = useState<FormErrors>(emptyFormErrors());
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const formRef = useRef<HTMLFormElement>(null);

  useEffect(() => {
    formRef.current?.querySelector<HTMLElement>("input, textarea")?.focus();
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const data = new FormData(event.currentTarget);
    setPending(true);
    setNotice(null);
    const result = await onSubmit(data);
    if (result === "no-changes") {
      setErrors(emptyFormErrors());
      setNotice("No changes to save.");
    } else if (result) {
      setErrors(result);
    }
    if (result !== null) setPending(false);
  }

  useEffect(() => {
    if (!pending && hasFormErrors(errors)) {
      formRef.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
    }
  }, [errors, pending]);

  return (
    <form
      ref={formRef}
      onSubmit={handleSubmit}
      noValidate
      aria-label={title}
      className="grid gap-4 rounded-control bg-paper p-[clamp(0.875rem,0.6rem+1vw,1.25rem)]"
    >
      <p className="m-0 font-bold">{title}</p>
      {children(errors, pending)}
      <FormErrorList errors={errors.form} />
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" variant="primary" disabled={pending}>
          {pending ? "Saving…" : submitLabel}
        </Button>
        <Button variant="quiet" disabled={pending} onClick={onCancel}>
          Cancel
        </Button>
        {notice && (
          <p role="status" className="m-0 font-bold text-ink-2">
            {notice}
          </p>
        )}
      </div>
    </form>
  );
}

function RecordRow({
  children,
  locked,
  busy,
  noun,
  onEdit,
  onDelete,
}: {
  children: ReactNode;
  locked: boolean;
  busy: boolean;
  noun: string;
  onEdit: () => void;
  onDelete: () => Promise<string | null>;
}) {
  const [confirming, setConfirming] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function remove() {
    setPending(true);
    setError(null);
    const problem = await onDelete();
    if (problem !== null) {
      setError(problem);
      setConfirming(false);
      setPending(false);
    }
  }

  return (
    <li className="grid gap-2 py-3">
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="min-w-0 flex-[1_1_16rem]">{children}</div>
        {!locked &&
          (confirming ? (
            <div
              role="group"
              aria-label={`Confirm deleting this ${noun}`}
              className="flex flex-wrap items-center gap-2"
            >
              <span className="text-small font-bold">Delete this {noun}?</span>
              <Button size="sm" variant="danger" disabled={pending} onClick={() => void remove()}>
                {pending ? "Deleting…" : "Yes, delete"}
              </Button>
              <Button size="sm" variant="quiet" disabled={pending} onClick={() => setConfirming(false)}>
                Keep
              </Button>
            </div>
          ) : (
            <div className="flex flex-wrap gap-2">
              <Button size="sm" disabled={busy} onClick={onEdit}>
                Edit
              </Button>
              <Button size="sm" variant="danger" disabled={busy} onClick={() => setConfirming(true)}>
                Delete
              </Button>
            </div>
          ))}
      </div>
      {error && (
        <p role="alert" className="m-0 rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red">
          {error}
        </p>
      )}
    </li>
  );
}

function VaccinationSummary({ record, overdue }: { record: VaccinationRead; overdue: boolean }) {
  return (
    <>
      <p className="m-0 font-bold [overflow-wrap:anywhere]">{record.vaccine_name}</p>
      <p className="m-0 text-small text-ink-2 [overflow-wrap:anywhere]">
        Given {formatDate(record.administered_on)}
        {record.administered_by && <> · by {record.administered_by}</>}
      </p>
      {record.next_due_on && (
        <p className="m-0 mt-0.5 flex flex-wrap items-center gap-2 text-small font-semibold">
          Next due {formatDate(record.next_due_on)}
          {overdue && <OverdueBadge />}
        </p>
      )}
    </>
  );
}

function CheckupSummary({ record }: { record: CheckupRead }) {
  const weight = formatWeight(record.weight_kg);
  const details = [record.vet_name && `Vet: ${record.vet_name}`, weight && `Weight: ${weight}`].filter(Boolean);
  return (
    <>
      <p className="m-0 font-bold">{formatDate(record.checkup_date)}</p>
      {details.length > 0 && <p className="m-0 text-small text-ink-2 [overflow-wrap:anywhere]">{details.join(" · ")}</p>}
      {record.next_checkup_date && (
        <p className="m-0 mt-0.5 text-small font-semibold">Next checkup {formatDate(record.next_checkup_date)}</p>
      )}
      {record.vet_notes && (
        <p className="m-0 mt-1 text-small whitespace-pre-line [overflow-wrap:anywhere]">{record.vet_notes}</p>
      )}
    </>
  );
}

function ListHeading({ id, title, count, action }: { id: string; title: string; count: number; action: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h3 id={id} tabIndex={-1} className={SUBHEADING}>
        {title} <span className="font-body text-base font-bold text-ink-2">({count})</span>
      </h3>
      {action}
    </div>
  );
}

export function HealthRecords({
  pet,
  locked,
  today,
  actions,
}: {
  pet: PetDetail;
  locked: boolean;
  today: string;
  actions: HealthActions;
}) {
  const [open, setOpen] = useState<Open>(null);
  const [notice, setNotice] = useState<Notice>(null);
  const sectionRef = useRef<HTMLElement>(null);
  const markerToday = todayUtc(new Date());
  const overdue = overdueVaccinationIds(pet.vaccinations, markerToday);
  const nextOverdue = pet.next_checkup_date !== null && pet.next_checkup_date < markerToday;
  const editing = !locked && open;

  useEffect(() => {
    if (window.location.hash === "#health") sectionRef.current?.scrollIntoView({ block: "start" });
  }, []);

  function finish(kind: Kind, next: Notice) {
    setOpen(null);
    setNotice(next);
    requestAnimationFrame(() => document.getElementById(`${kind}s-title`)?.focus());
  }

  function settle(kind: Kind, failure: HealthFailure): FormErrors | null {
    if (failure.kind === "invalid") return failure.errors;
    if (failure.kind === "signed-out" || failure.kind === "onboarding") return null;
    if (failure.kind === "locked") finish(kind, { tone: "alert", text: LOCKED_MESSAGE });
    else if (failure.kind === "gone") finish(kind, { tone: "alert", text: GONE_MESSAGE });
    else return { fields: {}, form: [failure.message] };
    return null;
  }

  async function run(kind: Kind, work: () => Promise<void>, done: string): Promise<FormErrors | null> {
    try {
      await work();
    } catch (error) {
      return settle(kind, healthFailure(error));
    }
    finish(kind, { tone: "status", text: done });
    return null;
  }

  async function remove(kind: Kind, work: () => Promise<void>): Promise<string | null> {
    try {
      await work();
    } catch (error) {
      const failure = healthFailure(error);
      const result = settle(kind, failure.kind === "invalid" ? { kind: "gone" } : failure);
      return result ? result.form[0] : null;
    }
    finish(kind, { tone: "status", text: `${NOUN[kind]} deleted.` });
    return null;
  }

  function openEditor(next: Open) {
    setNotice(null);
    setOpen(next);
  }

  const addButton = (kind: Kind) =>
    locked ? null : (
      <Button size="sm" disabled={!!editing} onClick={() => openEditor({ kind, id: "new" })}>
        Add {NOUN[kind].toLowerCase()}
      </Button>
    );

  const vaccinationEditor = (record: VaccinationRead | null) => (
    <RecordEditor
      title={record ? `Edit ${record.vaccine_name}` : "New vaccination"}
      submitLabel={record ? "Save vaccination" : "Add vaccination"}
      onCancel={() => finish("vaccination", null)}
      onSubmit={async (form) => {
        const values = vaccinationValuesFrom(form);
        const errors = validateVaccination(values, today);
        if (hasFormErrors(errors)) return errors;
        if (!record) {
          return run("vaccination", () => actions.addVaccination(buildVaccinationCreate(values)), "Vaccination added.");
        }
        const changes = buildVaccinationUpdate(values, record);
        if (Object.keys(changes).length === 0) return "no-changes";
        return run("vaccination", () => actions.updateVaccination(record.id, changes), "Vaccination updated.");
      }}
    >
      {(errors, disabled) => (
        <VaccinationFields
          values={record ? vaccinationValuesFromRecord(record) : EMPTY_VACCINATION}
          errors={errors}
          disabled={disabled}
          today={today}
        />
      )}
    </RecordEditor>
  );

  const checkupEditor = (record: CheckupRead | null) => (
    <RecordEditor
      title={record ? `Edit checkup of ${formatDate(record.checkup_date)}` : "New checkup"}
      submitLabel={record ? "Save checkup" : "Add checkup"}
      onCancel={() => finish("checkup", null)}
      onSubmit={async (form) => {
        const values = checkupValuesFrom(form);
        const errors = validateCheckup(values, today);
        if (hasFormErrors(errors)) return errors;
        if (!record) return run("checkup", () => actions.addCheckup(buildCheckupCreate(values)), "Checkup added.");
        const changes = buildCheckupUpdate(values, record);
        if (Object.keys(changes).length === 0) return "no-changes";
        return run("checkup", () => actions.updateCheckup(record.id, changes), "Checkup updated.");
      }}
    >
      {(errors, disabled) => (
        <CheckupFields
          values={record ? checkupValuesFromRecord(record) : EMPTY_CHECKUP}
          errors={errors}
          disabled={disabled}
          today={today}
        />
      )}
    </RecordEditor>
  );

  const isOpen = (kind: Kind, id: string) => !locked && open?.kind === kind && open.id === id;

  return (
    <section id="health" ref={sectionRef} aria-labelledby="health-title" className="grid scroll-mt-6 gap-5">
      <div className="grid gap-1.5">
        <h2 id="health-title" className="m-0 font-display text-section font-extrabold tracking-[-0.02em]">
          Health records
        </h2>
        <p className="m-0 flex flex-wrap items-center gap-x-5 gap-y-1 text-meta text-ink-2">
          <span>
            Last checkup{" "}
            <b className="text-ink">{pet.last_checkup_date ? formatDate(pet.last_checkup_date) : "none recorded"}</b>
          </span>
          <span>
            Next checkup{" "}
            <b className="text-ink">{pet.next_checkup_date ? formatDate(pet.next_checkup_date) : "not scheduled"}</b>
            {nextOverdue && (
              <span className="ml-2">
                <OverdueBadge />
              </span>
            )}
          </span>
        </p>
        {locked && (
          <p className="m-0 mt-1 text-small font-semibold text-ink-2">
            Health records are read-only for adopted and archived pets.
          </p>
        )}
      </div>
      {notice && (
        <p
          role={notice.tone}
          className={
            notice.tone === "alert"
              ? "m-0 rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red"
              : "m-0 rounded-control bg-sage/40 px-4 py-3 font-bold"
          }
        >
          {notice.text}
        </p>
      )}

      <div className="grid gap-3">
        <ListHeading
          id="vaccinations-title"
          title="Vaccinations"
          count={pet.vaccinations.length}
          action={addButton("vaccination")}
        />
        {isOpen("vaccination", "new") && vaccinationEditor(null)}
        {pet.vaccinations.length === 0 ? (
          <p className="m-0 text-ink-2">No vaccinations recorded yet.</p>
        ) : (
          <ul
            role="list"
            aria-labelledby="vaccinations-title"
            className="m-0 list-none divide-y divide-rule border-y border-rule p-0"
          >
            {pet.vaccinations.map((record) =>
              isOpen("vaccination", record.id) ? (
                <li key={record.id} className="py-3">
                  {vaccinationEditor(record)}
                </li>
              ) : (
                <RecordRow
                  key={record.id}
                  locked={locked}
                  busy={!!editing}
                  noun="vaccination"
                  onEdit={() => openEditor({ kind: "vaccination", id: record.id })}
                  onDelete={() => remove("vaccination", () => actions.deleteVaccination(record.id))}
                >
                  <VaccinationSummary record={record} overdue={overdue.has(record.id)} />
                </RecordRow>
              ),
            )}
          </ul>
        )}
      </div>

      <div className="grid gap-3">
        <ListHeading
          id="checkups-title"
          title="Checkups"
          count={pet.health_checkups.length}
          action={addButton("checkup")}
        />
        {isOpen("checkup", "new") && checkupEditor(null)}
        {pet.health_checkups.length === 0 ? (
          <p className="m-0 text-ink-2">No checkups recorded yet.</p>
        ) : (
          <ul
            role="list"
            aria-labelledby="checkups-title"
            className="m-0 list-none divide-y divide-rule border-y border-rule p-0"
          >
            {pet.health_checkups.map((record) =>
              isOpen("checkup", record.id) ? (
                <li key={record.id} className="py-3">
                  {checkupEditor(record)}
                </li>
              ) : (
                <RecordRow
                  key={record.id}
                  locked={locked}
                  busy={!!editing}
                  noun="checkup"
                  onEdit={() => openEditor({ kind: "checkup", id: record.id })}
                  onDelete={() => remove("checkup", () => actions.deleteCheckup(record.id))}
                >
                  <CheckupSummary record={record} />
                </RecordRow>
              ),
            )}
          </ul>
        )}
      </div>
    </section>
  );
}
