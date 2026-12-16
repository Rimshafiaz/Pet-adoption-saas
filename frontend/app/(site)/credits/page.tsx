import type { Metadata } from "next";

import { PageHeading } from "@/components/ui/states";

export const metadata: Metadata = { title: "Photo credits" };

type Credit = { pets: string; author: string; license: string; licenseUrl: string; source: string };

const BY_SA_2 = "https://creativecommons.org/licenses/by-sa/2.0/";
const BY_SA_3 = "https://creativecommons.org/licenses/by-sa/3.0/";
const BY_SA_4 = "https://creativecommons.org/licenses/by-sa/4.0/";
const COMMONS = "https://commons.wikimedia.org/wiki/File:";

const CREDITS: Credit[] = [
  { pets: "Pista", author: "Charles J. Sharp", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Rose-ringed_parakeet_(Psittacula_krameri_borealis)_male_Jaipur_2.jpg" },
  { pets: "Tota", author: "Saif-ul Islam Shah", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Budgerigar_(Karayil).jpg" },
  { pets: "Simba", author: "Takashi(aes256)", license: "CC BY-SA 2.0", licenseUrl: BY_SA_2, source: "Persian_in_Cat_Cafe.jpg" },
  { pets: "Milo", author: "Whitepatrick", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Sealpoint-siamese-hybrid.jpg" },
  { pets: "Ginger", author: "Lindsey40186", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Cat,_Standard_Orange_Tabby.jpg" },
  { pets: "Mano", author: "mar2194", license: "CC0", licenseUrl: "https://creativecommons.org/publicdomain/zero/1.0/", source: "Black_Cat_Nala.jpg" },
  { pets: "Mishi", author: "Alvesgaspar", license: "CC BY-SA 3.0", licenseUrl: BY_SA_3, source: "Cat_November_2010-1a.jpg" },
  { pets: "Nimmo", author: "Alvesgaspar", license: "CC BY-SA 3.0", licenseUrl: BY_SA_3, source: "Cat_August_2010-4.jpg" },
  { pets: "Bruno", author: "Dr. Manfred Herrmann, ADRK e.V.", license: "CC BY-SA 3.0", licenseUrl: BY_SA_3, source: "Rottweiler_standing_facing_left.jpg" },
  { pets: "Lucy", author: "IDS.photos from Tiverton, UK", license: "CC BY-SA 2.0", licenseUrl: BY_SA_2, source: "Labrador_on_Quantock_(2175262184).jpg" },
  { pets: "Laali", author: "Netrikan", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Pariah_Dog.jpg" },
  { pets: "Rani", author: "Solise", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Indian_Pariah_Dog_named_Scratchy_standing.jpg" },
  { pets: "Tommy", author: "Kedarblade", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Indie_Dog.jpg" },
  { pets: "Moti", author: "iMahesh", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "An_Indie_on_Chirala_beach.jpg" },
  { pets: "Gola", author: "Emmaima", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Lionhead_rabbit_Dobby.jpg" },
  { pets: "Snowy", author: "Friedrich Haag", license: "CC BY-SA 4.0", licenseUrl: BY_SA_4, source: "Heimtier_004_2023_08_26.jpg" },
];

export default function CreditsPage() {
  return (
    <>
      <PageHeading title="Photo credits" />
      <p className="m-0 mb-6 max-w-[60ch] text-ink-2">
        These demo listings use representative photos from Wikimedia Commons, not photos of the listed animals. Thank
        you to the photographers below. The photos are shown unchanged apart from resizing.
      </p>
      <ul className="m-0 grid list-none gap-3 p-0">
        {CREDITS.map((credit) => (
          <li key={credit.pets} className="rounded-card bg-paper px-5 py-4">
            <p className="m-0 font-bold">{credit.pets}</p>
            <p className="m-0 mt-1 text-meta text-ink-2">
              Photo by {credit.author} ·{" "}
              <a href={credit.licenseUrl} className="text-ink underline" rel="license noreferrer" target="_blank">
                {credit.license}
              </a>{" "}
              ·{" "}
              <a href={`${COMMONS}${credit.source}`} className="text-ink underline" rel="noreferrer" target="_blank">
                Source
              </a>
            </p>
          </li>
        ))}
      </ul>
    </>
  );
}
