import type { Metadata } from "next";

import { RequireAccount } from "@/components/account/require-account";
import { AccountProvider } from "@/lib/account/account-context";

export const metadata: Metadata = { title: "My account" };

export default function MeLayout({ children }: LayoutProps<"/me">) {
  return (
    <AccountProvider>
      <RequireAccount className="max-w-xl">{children}</RequireAccount>
    </AccountProvider>
  );
}
