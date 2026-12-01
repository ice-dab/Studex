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

// Landing v2 — visual reconstruction of the reference site
// (docs/reconstruction/). Full-bleed: `.l2-shell` negates the root layout's
// <main> padding like `.auth-shell` does for login/signup.
export function LandingClient() {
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
