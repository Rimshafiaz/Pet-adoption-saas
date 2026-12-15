import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Adopted pets" };

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
