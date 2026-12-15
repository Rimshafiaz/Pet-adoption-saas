import type { Metadata } from "next";
import { Suspense } from "react";

import { ShelterArea } from "@/components/account/shelter-area";
import { MAIN_CLASS } from "@/components/layout/account-chrome";
import { HeaderBar } from "@/components/layout/header-bar";
import { SkipLink } from "@/components/layout/skip-link";
import { LoadingState } from "@/components/ui/states";
import { AccountProvider } from "@/lib/account/account-context";

export const metadata: Metadata = { title: { default: "Shelter", template: "%s · Pet Adoption" } };

export default function ShelterLayout({ children }: LayoutProps<"/shelter">) {
  return (
    <>
      <SkipLink />
      <Suspense
        fallback={
          <>
            <HeaderBar />
            <main id="main" className={MAIN_CLASS}>
              <LoadingState label="Loading your account…" />
            </main>
          </>
        }
      >
        <AccountProvider>
          <ShelterArea>{children}</ShelterArea>
        </AccountProvider>
      </Suspense>
    </>
  );
}
