import type { Metadata } from "next";

export const metadata: Metadata = { title: "My account" };

export default function MeLayout({ children }: LayoutProps<"/me">) {
  return children;
}
