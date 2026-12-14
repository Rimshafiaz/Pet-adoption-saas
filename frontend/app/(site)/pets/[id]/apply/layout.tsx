import type { Metadata } from "next";
import { Suspense, type ReactNode } from "react";

import { RequireAccount } from "@/components/account/require-account";
import { LoadingState } from "@/components/ui/states";
import { AccountProvider } from "@/lib/account/account-context";

export const metadata: Metadata = { title: "Apply to adopt" };

export default function ApplyLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<LoadingState label="Loading your account…" className="max-w-xl" />}>
      <AccountProvider>
        <RequireAccount role="adopter" className="max-w-xl">
          {children}
        </RequireAccount>
      </AccountProvider>
    </Suspense>
  );
}
