import type { Metadata } from "next";

export const metadata: Metadata = { title: "Your pets" };

export default function ShelterPetsLayout({ children }: LayoutProps<"/shelter/pets">) {
  return children;
}
