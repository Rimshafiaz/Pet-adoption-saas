import Link from "next/link";

import { chipClasses } from "@/components/ui/chip";
import { cx } from "@/lib/cx";
import {
  AGE_BAND_KEYS,
  AGE_BANDS,
  activeFilterCount,
  browseHref,
  DEFAULT_FILTERS,
  LISTING_STATUSES,
  type PetFilters,
  SEXES,
  SIZES,
  SPECIES,
} from "@/lib/pets/filters";
import { speciesPlural } from "@/lib/pets/format";
import { statusLabel } from "@/components/ui/status-pill";

type Option = { label: string; changes: Partial<PetFilters>; current: boolean };

function groups(filters: PetFilters): { id: string; label: string; options: Option[] }[] {
  const any = (key: "species" | "size" | "sex" | "age"): Option => ({
    label: "Any",
    changes: { [key]: null },
    current: filters[key] === null,
  });
  return [
    {
      id: "status",
      label: "Status",
      options: LISTING_STATUSES.map((status) => ({
        label: statusLabel(status),
        changes: { status },
        current: filters.status === status,
      })),
    },
    {
      id: "species",
      label: "Species",
      options: [
        any("species"),
        ...SPECIES.map((species) => ({
          label: speciesPlural(species),
          changes: { species },
          current: filters.species === species,
        })),
      ],
    },
    {
      id: "age",
      label: "Age",
      options: [
        any("age"),
        ...AGE_BAND_KEYS.map((age) => ({
          label: AGE_BANDS[age].label,
          changes: { age },
          current: filters.age === age,
        })),
      ],
    },
    {
      id: "size",
      label: "Size",
      options: [
        any("size"),
        ...SIZES.map((size) => ({
          label: size === "unknown" ? "Unknown" : size[0].toUpperCase() + size.slice(1),
          changes: { size },
          current: filters.size === size,
        })),
      ],
    },
    {
      id: "sex",
      label: "Sex",
      options: [
        any("sex"),
        ...SEXES.map((sex) => ({
          label: sex === "unknown" ? "Unknown" : sex[0].toUpperCase() + sex.slice(1),
          changes: { sex },
          current: filters.sex === sex,
        })),
      ],
    },
  ];
}

export function FilterBar({ filters }: { filters: PetFilters }) {
  const active = activeFilterCount(filters);
  return (
    <details className="filter-panel mb-6 rounded-card bg-paper">
      <summary className="flex min-h-12 cursor-pointer items-center justify-between gap-3 rounded-card px-4 font-extrabold">
        <span>
          Filters{active > 0 && <span className="ml-2 rounded-full bg-yellow px-2 py-0.5 text-sm">{active}</span>}
        </span>
        <span aria-hidden="true" className="filter-chevron select-chevron size-5 bg-center" />
      </summary>
      <div className="flex flex-wrap gap-x-14 gap-y-6 px-4 pt-1 pb-5 lg:px-6 lg:pt-6 lg:pb-6">
        {groups(filters).map((group) => (
          <div key={group.id} role="group" aria-labelledby={`filter-${group.id}`} className="min-w-0 max-w-full">
            <p
              id={`filter-${group.id}`}
              className="m-0 mb-3 text-label font-extrabold tracking-[0.09em] text-ink-2 uppercase"
            >
              {group.label}
            </p>
            <ul role="list" className="m-0 flex list-none flex-wrap gap-2 p-0">
              {group.options.map((option) => (
                <li key={option.label}>
                  <Link
                    href={browseHref(filters, option.changes)}
                    aria-current={option.current ? "true" : undefined}
                    scroll={false}
                    className={cx(chipClasses(option.current, "large"), "max-nav:h-11")}
                  >
                    {option.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
        {filters.age && (
          <p className="m-0 self-end text-sm text-ink-2">
            Pets whose age isn’t known are hidden while an age is chosen.
          </p>
        )}
        {active > 0 && (
          <p className="m-0 self-end">
            <Link
              href={browseHref(DEFAULT_FILTERS)}
              className="inline-flex min-h-11 items-center font-extrabold underline decoration-2 underline-offset-4 hover:decoration-coral"
            >
              Clear filters
            </Link>
          </p>
        )}
      </div>
    </details>
  );
}
