import type { Metadata } from "next";

import { RequireAccount } from "@/components/account/require-account";
import { AccountProvider } from "@/lib/account/account-context";

export const metadata: Metadata = { title: "Finish setting up" };

export default function OnboardingLayout({ children }: LayoutProps<"/onboarding">) {
  return (
    <AccountProvider>
      <RequireAccount kind="onboarding" className="mx-auto w-full max-w-xl">
        {children}
      </RequireAccount>
    </AccountProvider>
  );
}
