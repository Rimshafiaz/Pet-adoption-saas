import type { Metadata } from "next";
import Link from "next/link";

import { SignUpForm } from "./signup-form";

export const metadata: Metadata = { title: "Sign up" };

export default function SignUpPage() {
  return (
    <div className="mx-auto flex min-h-main w-full max-w-[36rem] flex-col justify-center pb-[clamp(2rem,10vh,6rem)] has-[[name=role][value=shelter]:checked]:justify-start">
      <h1 className="m-0 mb-8 text-center font-display text-[clamp(2.5rem,1.9rem+2.2vw,3.5rem)] leading-[1.05] font-extrabold tracking-[-0.03em]">
        Create an account
      </h1>
      <SignUpForm />
      <p className="mt-7 mb-0 text-center text-lead text-ink-2">
        Already have an account?{" "}
        <Link href="/login" className="font-bold text-ink">
          Log in
        </Link>
      </p>
    </div>
  );
}
