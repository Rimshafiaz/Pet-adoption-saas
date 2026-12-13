import Link from "next/link";
import type { ButtonHTMLAttributes, ComponentProps } from "react";

import { cx } from "@/lib/cx";

export type ButtonVariant = "primary" | "dark" | "secondary" | "quiet" | "danger";
export type ButtonSize = "md" | "sm" | "icon";

type StyleProps = { variant?: ButtonVariant; size?: ButtonSize };

const BASE =
  "inline-flex shrink-0 items-center justify-center gap-2 whitespace-nowrap rounded-control font-body font-extrabold leading-none no-underline transition-[background-color,transform,box-shadow] duration-100 cursor-pointer";

const PRESSABLE = "active:translate-y-0.5 active:shadow-lip-pressed";

const VARIANTS: Record<ButtonVariant, string> = {
  primary: `bg-coral text-ink shadow-lip hover:bg-coral-hover ${PRESSABLE}`,
  dark: `bg-ink text-yellow shadow-lip-dark hover:bg-black ${PRESSABLE}`,
  secondary: `bg-sand text-ink shadow-lip hover:bg-sand-2 ${PRESSABLE}`,
  quiet:
    "bg-transparent text-ink underline decoration-2 underline-offset-4 hover:decoration-coral",
  danger: `bg-transparent text-red shadow-outline-danger hover:bg-red-wash ${PRESSABLE}`,
};

const SIZES: Record<ButtonSize, string> = {
  md: "h-11 px-5 text-[15px]",
  sm: "h-[34px] px-3.5 text-[13px] max-nav:h-11",
  icon: "size-11 rounded-full p-0",
};

export function buttonClasses({ variant = "secondary", size = "md" }: StyleProps = {}): string {
  return cx(BASE, VARIANTS[variant], SIZES[size], variant === "quiet" && size !== "icon" && "px-1.5");
}

const DISABLED = "disabled:cursor-not-allowed disabled:opacity-40 disabled:translate-y-0";

export function Button({
  variant,
  size,
  className,
  type = "button",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & StyleProps) {
  return <button type={type} className={cx(buttonClasses({ variant, size }), DISABLED, className)} {...props} />;
}

export function ButtonLink({ variant, size, className, ...props }: ComponentProps<typeof Link> & StyleProps) {
  return <Link className={cx(buttonClasses({ variant, size }), className)} {...props} />;
}
