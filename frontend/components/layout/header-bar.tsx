import type { ReactNode } from "react";

import { Wordmark } from "./wordmark";

export const HEADER_ALERTS_ID = "header-alerts";

export function HeaderBar({ children }: { children?: ReactNode }) {
  return (
    <header className="bg-yellow">
      <div className="page-container relative flex min-h-[68px] items-center gap-6 max-nav:min-h-14">
        <Wordmark />
        {children}
      </div>
      <div id={HEADER_ALERTS_ID} />
    </header>
  );
}
