import type { ReactNode } from "react";

import { cx } from "@/lib/cx";

import { Button } from "./button";

export function LoadingState({ label = "Loading…", className }: { label?: string; className?: string }) {
  return (
    <div role="status" aria-live="polite" className={cx("flex items-center gap-3 py-6 font-semibold text-ink-2", className)}>
      <span aria-hidden="true" className="size-2.5 animate-pulse rounded-full bg-coral" />
      {label}
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
  className,
}: {
  title?: string;
  message: ReactNode;
  onRetry?: () => void;
  className?: string;
}) {
  return (
    <div role="alert" className={cx("grid justify-items-start gap-3 rounded-card bg-rose/50 p-5", className)}>
      <p className="m-0 font-display text-xl leading-tight font-bold">{title}</p>
      <p className="m-0 text-ink-2">{message}</p>
      {onRetry && (
        <Button variant="dark" size="sm" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  children,
  action,
  className,
}: {
  title: string;
  children?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cx("grid justify-items-start gap-3 rounded-card bg-sand p-5", className)}>
      <p className="m-0 font-display text-xl leading-tight font-bold">{title}</p>
      {children && <div className="text-ink-2">{children}</div>}
      {action}
    </div>
  );
}

export function PageHeading({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-baseline gap-x-4 gap-y-2">
      <h1 className="m-0 font-display text-[clamp(2rem,1.25rem+3vw,2.5rem)] leading-[1.05] font-extrabold tracking-[-0.03em]">{title}</h1>
      {children}
    </div>
  );
}
