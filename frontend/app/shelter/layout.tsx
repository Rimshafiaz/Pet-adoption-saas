import type { Metadata } from "next";
import { Suspense } from "react";

import { ShelterArea } from "@/components/account/shelter-area";
import { LoadingState } from "@/components/ui/states";
import { AccountProvider } from "@/lib/account/account-context";

export const metadata: Metadata = { title: { default: "Shelter", template: "%s · Pet Adoption" } };

export default function ShelterLayout({ children }: LayoutProps<"/shelter">) {
  return (
    <>
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-control focus:bg-ink focus:px-4 focus:py-2 focus:font-bold focus:text-yellow"
      >
        Skip to content
      </a>
      <Suspense
        fallback={
          <div className="mx-auto w-full max-w-xl px-gutter py-8">
            <LoadingState label="Loading your account…" />
          </div>
        }
      >
        <AccountProvider>
          <ShelterArea>{children}</ShelterArea>
        </AccountProvider>
      </Suspense>
    </>
  );
}
