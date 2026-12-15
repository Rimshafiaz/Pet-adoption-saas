import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { PageHeading } from "@/components/ui/states";

import { LoginForm } from "./login-form";

export const metadata: Metadata = { title: "Log in" };

async function LoginFormWithRedirect({ searchParams }: Pick<PageProps<"/login">, "searchParams">) {
  const { next } = await searchParams;
  return <LoginForm next={typeof next === "string" ? next : null} />;
}

export default function LoginPage({ searchParams }: PageProps<"/login">) {
  return (
    <div className="mx-auto flex min-h-main w-full max-w-[36rem] flex-col justify-center">
      <PageHeading title="Log in" />
      <Suspense>
        <LoginFormWithRedirect searchParams={searchParams} />
      </Suspense>
      <p className="mt-6 mb-0 text-ink-2">
        New to Pet Adoption?{" "}
        <Link href="/signup" className="font-bold text-ink">
          Create an account
        </Link>
      </p>
    </div>
  );
}
