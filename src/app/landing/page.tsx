import type { Metadata } from "next";
import { LandingClient } from "@/components/landing/LandingClient";

const description =
  "Situdex grades every source on four visible signals — citation band, retraction status, predatory checklist and metadata — so you know what is safe to cite before you cite it. Product previews on this page are illustrative mockups with sample data.";

export const metadata: Metadata = {
  title: { absolute: "Situdex — Credibility you can see" },
  description,
  alternates: { canonical: "/landing" },
  openGraph: {
    title: "Situdex — Credibility you can see",
    description,
    type: "website",
  },
};

export default function Page() {
  return <LandingClient />;
}
