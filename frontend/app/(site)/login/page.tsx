import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { LoginForm } from "./login-form";

export const metadata: Metadata = { title: "Log in" };

async function LoginFormWithRedirect({ searchParams }: Pick<PageProps<"/login">, "searchParams">) {
  const { next } = await searchParams;
  return <LoginForm next={typeof next === "string" ? next : null} />;
}

export default function LoginPage({ searchParams }: PageProps<"/login">) {
  return (
    <div className="mx-auto flex min-h-main w-full max-w-[36rem] flex-col justify-center pb-[clamp(2rem,10vh,6rem)]">
      <h1 className="m-0 mb-8 text-center font-display text-[clamp(2.5rem,1.9rem+2.2vw,3.5rem)] leading-[1.05] font-extrabold tracking-[-0.03em]">
        Log in
      </h1>
      <Suspense>
        <LoginFormWithRedirect searchParams={searchParams} />
      </Suspense>
      <p className="mt-7 mb-0 text-center text-lead text-ink-2">
        New to Pet Adoption?{" "}
        <Link href="/signup" className="font-bold text-ink">
          Create an account
        </Link>
      </p>
    </div>
  );
}
