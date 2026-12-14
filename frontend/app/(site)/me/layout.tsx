import type { Metadata } from "next";
import { Suspense } from "react";

import { RequireAccount } from "@/components/account/require-account";
import { AdopterTabs } from "@/components/adopter/adopter-tabs";
import { LoadingState } from "@/components/ui/states";
import { AccountProvider } from "@/lib/account/account-context";

export const metadata: Metadata = { title: { default: "My account", template: "%s · Pet Adoption" } };

export default function MeLayout({ children }: LayoutProps<"/me">) {
  return (
    <Suspense fallback={<LoadingState label="Loading your account…" className="max-w-xl" />}>
      <AccountProvider>
        <RequireAccount className="max-w-xl">
          <AdopterTabs />
          {children}
        </RequireAccount>
      </AccountProvider>
    </Suspense>
  );
}
