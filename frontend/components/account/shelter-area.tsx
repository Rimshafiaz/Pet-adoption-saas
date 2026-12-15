"use client";

import type { ReactNode } from "react";

import { RequireAccount } from "@/components/account/require-account";
import { AccountChrome } from "@/components/layout/account-chrome";

export function ShelterArea({ children }: { children: ReactNode }) {
  return (
    <AccountChrome>
      <RequireAccount role="shelter" className="max-w-xl">{children}</RequireAccount>
    </AccountChrome>
  );
}
