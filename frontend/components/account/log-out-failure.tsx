"use client";

import { Button } from "@/components/ui/button";
import { cx } from "@/lib/cx";

export function LogOutFailure({
  message,
  pending,
  onRetry,
  onDismiss,
  className,
}: {
  message: string;
  pending: boolean;
  onRetry: () => void;
  onDismiss: () => void;
  className?: string;
}) {
  return (
    <div role="alert" className={cx("flex flex-wrap items-center gap-x-4 gap-y-2 bg-rose font-semibold", className)}>
      <span className="mr-auto">{message}</span>
      <div className="flex items-center gap-4">
        <Button variant="dark" size="sm" onClick={onRetry} disabled={pending}>
          Try again
        </Button>
        <Button variant="quiet" size="sm" onClick={onDismiss}>
          Dismiss
        </Button>
      </div>
    </div>
  );
}
