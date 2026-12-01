"use client";

import { Header2 } from "@/components/landing/Header2";
import { Hero } from "@/components/landing/Hero";
import { Marquee } from "@/components/landing/Marquee";
import { ProblemSection, HowItWorks } from "@/components/landing/ProblemSection";
import { DemoSection } from "@/components/landing/DemoSection";
import { MethodSection } from "@/components/landing/MethodSection";
import { RubricSection } from "@/components/landing/RubricSection";
import { PricingSection } from "@/components/landing/PricingSection";
import { FaqSection } from "@/components/landing/FaqSection";
import { Footer2 } from "@/components/landing/Footer2";
import type { Metadata } from "next";

const description =
  "Studex grades every source on four visible signals — citation band, retraction status, predatory checklist and metadata — so you know what is safe to cite before you cite it. Product previews on this page are illustrative mockups with sample data.";

export const metadata: Metadata = {
  title: "Studex — Credibility you can see",
  description,
  alternates: { canonical: "/landing" },
  openGraph: {
    title: "Studex — Credibility you can see",
    description,
    type: "website",
  },
};

// Landing v2 — visual reconstruction of the reference site
// (docs/reconstruction/). Full-bleed: `.l2-shell` negates the root layout's
// <main> padding like `.auth-shell` does for login/signup.
export default function Page() {
  return (
    <div className="l2-shell flex min-h-screen flex-col bg-[#FAFAF8] text-ink2">
      <a href="#demo" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[60] focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:text-sm focus:font-semibold">
        Skip to content
      </a>
      <Header2 />
      <main id="content" className="flex-1">
        <Hero />
        <Marquee />
        <ProblemSection />
        <DemoSection />
        <MethodSection />
        <HowItWorks />
        <RubricSection />
        <PricingSection />
        <FaqSection />
      </main>
      <Footer2 />
    </div>
  );
}
