import Link from "next/link";

import { buttonClasses } from "@/components/ui/button";
import { browseHref, pageCount, type PetFilters } from "@/lib/pets/filters";

export function Pagination({ filters, total }: { filters: PetFilters; total: number }) {
  const pages = pageCount(total);
  if (pages <= 1) return null;
  const page = Math.min(filters.page, pages);
  const disabled = "pointer-events-none opacity-40";
  return (
    <nav aria-label="Pagination" className="mt-8 flex flex-wrap items-center justify-between gap-3">
      {page > 1 ? (
        <Link href={browseHref(filters, { page: page - 1 })} rel="prev" className={buttonClasses()}>
          ← Previous
        </Link>
      ) : (
        <span aria-disabled="true" className={`${buttonClasses()} ${disabled}`}>
          ← Previous
        </span>
      )}
      <p className="m-0 text-ink-2">
        Page {page} of {pages}
      </p>
      {page < pages ? (
        <Link href={browseHref(filters, { page: page + 1 })} rel="next" className={buttonClasses()}>
          Next →
        </Link>
      ) : (
        <span aria-disabled="true" className={`${buttonClasses()} ${disabled}`}>
          Next →
        </span>
      )}
    </nav>
  );
}
