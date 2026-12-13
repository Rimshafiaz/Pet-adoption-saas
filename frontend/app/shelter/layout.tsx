import type { Metadata } from "next";

import { ShelterArea } from "@/components/account/shelter-area";
import { AccountProvider } from "@/lib/account/account-context";

export const metadata: Metadata = { title: "Shelter" };

export default function ShelterLayout({ children }: LayoutProps<"/shelter">) {
  return (
    <>
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-control focus:bg-ink focus:px-4 focus:py-2 focus:font-bold focus:text-yellow"
      >
        Skip to content
      </a>
      <AccountProvider>
        <ShelterArea>{children}</ShelterArea>
      </AccountProvider>
    </>
  );
}
