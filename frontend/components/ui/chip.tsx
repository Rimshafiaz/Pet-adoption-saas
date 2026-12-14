import type { ButtonHTMLAttributes } from "react";

import { cx } from "@/lib/cx";

export function chipClasses(pressed: boolean): string {
  return cx(
    "inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-full px-[15px] text-sm font-bold",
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
