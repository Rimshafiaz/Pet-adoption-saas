import { useId, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";

import { cx } from "@/lib/cx";

export type ControlProps = {
  id: string;
  "aria-invalid"?: true;
  "aria-describedby"?: string;
};

export function Field({
  label,
  hint,
  error,
  size = "default",
  className,
  children,
}: {
  label: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
  size?: "default" | "large";
  className?: string;
  children: (control: ControlProps) => ReactNode;
}) {
  const large = size === "large";
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [hintId, errorId].filter(Boolean).join(" ") || undefined;
  return (
    <div className={cx("grid content-start", large ? "gap-2.5" : "gap-1.5", className)}>
      <label
        htmlFor={id}
        className={large ? "font-display text-question font-extrabold tracking-[-0.01em]" : "text-small font-bold"}
      >
        {label}
      </label>
      {large && hint && (
        <p id={hintId} className="-mt-1 text-base text-ink-2">
          {hint}
        </p>
      )}
      {children({ id, "aria-invalid": error ? true : undefined, "aria-describedby": describedBy })}
      {!large && hint && (
        <p id={hintId} className="text-small text-ink-2">
          {hint}
        </p>
      )}
      {error && (
        <p id={errorId} className={large ? "text-meta font-bold text-red" : "text-small font-bold text-red"}>
          {error}
        </p>
      )}
    </div>
  );
}

const CONTROL =
  "w-full rounded-control border-[1.5px] border-rule-input bg-paper px-3.5 font-body text-base font-medium text-ink transition-colors duration-100 placeholder:text-ink-3 hover:border-rule-input-hover focus:border-ink focus:shadow-focus-ring focus:outline-none aria-invalid:border-red aria-invalid:bg-red-tint disabled:cursor-not-allowed disabled:opacity-50";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cx(CONTROL, "h-[46px]", className)} {...props} />;
}

export function Textarea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={cx(CONTROL, "min-h-28 py-2.5", className)} {...props} />;
}

export function Select({ className, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cx(CONTROL, "select-chevron h-[46px] appearance-none pr-10", className)} {...props} />;
}

export function Checkbox({
  label,
  className,
  ...props
}: Omit<InputHTMLAttributes<HTMLInputElement>, "type"> & { label: ReactNode }) {
  return (
    <label className={cx("flex cursor-pointer items-center gap-2.5 font-semibold", className)}>
      <input
        type="checkbox"
        className="grid size-[22px] shrink-0 cursor-pointer appearance-none place-items-center rounded-[7px] border-[1.5px] border-rule-input bg-paper checked:border-ink checked:bg-ink checked:after:h-[5px] checked:after:w-2.5 checked:after:translate-x-px checked:after:-translate-y-px checked:after:-rotate-45 checked:after:border-b-[2.5px] checked:after:border-l-[2.5px] checked:after:border-yellow checked:after:content-[''] disabled:cursor-not-allowed disabled:opacity-50"
        {...props}
      />
      {label}
    </label>
  );
}
