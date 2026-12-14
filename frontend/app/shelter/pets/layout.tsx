import type { Metadata } from "next";

export const metadata: Metadata = { title: { default: "Your pets", template: "%s · Pet Adoption" } };

export default function ShelterPetsLayout({ children }: LayoutProps<"/shelter/pets">) {
  return children;
}
