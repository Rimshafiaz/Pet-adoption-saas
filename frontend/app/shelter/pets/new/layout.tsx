import type { Metadata } from "next";

export const metadata: Metadata = { title: "Add a pet" };

export default function NewPetLayout({ children }: LayoutProps<"/shelter/pets/new">) {
  return children;
}
