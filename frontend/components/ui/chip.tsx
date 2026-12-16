import type { ButtonHTMLAttributes } from "react";

import { cx } from "@/lib/cx";

export function chipClasses(pressed: boolean, size: "default" | "large" = "default"): string {
  return cx(
    "inline-flex cursor-pointer items-center gap-1.5 rounded-full font-bold",
    size === "large" ? "h-8 px-[11px] text-small" : "h-9 px-[15px] text-small",
    pressed ? "bg-ink text-yellow" : "bg-sand text-ink hover:bg-sand-2",
  );
}

export function Chip({
  pressed,
  className,
  type = "button",
  ...props
}: Omit<ButtonHTMLAttributes<HTMLButtonElement>, "aria-pressed"> & { pressed: boolean }) {
  return <button type={type} aria-pressed={pressed} className={cx(chipClasses(pressed), className)} {...props} />;
}
