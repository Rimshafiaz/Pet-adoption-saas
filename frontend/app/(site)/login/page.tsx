import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeading } from "@/components/ui/states";
import { safeNext } from "@/lib/auth/redirect";

import { LoginForm } from "./login-form";

export const metadata: Metadata = { title: "Log in" };

async function LoginFormWithRedirect({ searchParams }: Pick<PageProps<"/login">, "searchParams">) {
  const { next } = await searchParams;
  return <LoginForm next={safeNext(next)} />;
}

export default function LoginPage({ searchParams }: PageProps<"/login">) {
  return (
    <div className="mx-auto w-full max-w-sm">
      <PageHeading title="Log in" />
      <Suspense>
        <LoginFormWithRedirect searchParams={searchParams} />
      </Suspense>
    </div>
  );
}
