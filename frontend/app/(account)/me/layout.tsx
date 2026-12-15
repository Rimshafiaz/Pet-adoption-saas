import type { Metadata } from "next";

import { RequireAccount } from "@/components/account/require-account";
import { AdopterTabs } from "@/components/adopter/adopter-tabs";

export const metadata: Metadata = { title: { default: "My account", template: "%s · Pet Adoption" } };

export default function MeLayout({ children }: LayoutProps<"/me">) {
  return (
    <RequireAccount className="max-w-xl">
      <AdopterTabs />
      {children}
    </RequireAccount>
  );
}
