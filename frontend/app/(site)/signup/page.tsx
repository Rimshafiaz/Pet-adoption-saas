import type { Metadata } from "next";
import Link from "next/link";

import { PageHeading } from "@/components/ui/states";

import { SignUpForm } from "./signup-form";

export const metadata: Metadata = { title: "Sign up" };

export default function SignUpPage() {
  return (
    <div className="mx-auto flex min-h-main w-full max-w-[36rem] flex-col justify-center has-[[name=role][value=shelter]:checked]:justify-start">
      <PageHeading title="Create an account" />
      <SignUpForm />
      <p className="mt-6 mb-0 text-ink-2">
        Already have an account?{" "}
        <Link href="/login" className="font-bold text-ink">
          Log in
        </Link>
      </p>
    </div>
  );
}
