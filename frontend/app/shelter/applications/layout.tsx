import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Applications" };

export default function ShelterApplicationsLayout({ children }: { children: ReactNode }) {
  return children;
}
