import { Suspense } from "react";

import { AccountChrome, MAIN_CLASS } from "@/components/layout/account-chrome";
import { HeaderBar } from "@/components/layout/header-bar";
import { SkipLink } from "@/components/layout/skip-link";
import { LoadingState } from "@/components/ui/states";
import { AccountProvider } from "@/lib/account/account-context";

export default function AccountLayout({ children }: { children: React.ReactNode }) {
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
          <AccountChrome>{children}</AccountChrome>
        </AccountProvider>
      </Suspense>
    </>
  );
}
