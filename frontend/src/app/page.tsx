"use client";

import Nav        from "@/components/landing/Nav";
import Hero       from "@/components/landing/Hero";
import StatsStrip from "@/components/landing/StatsStrip";
import Features   from "@/components/landing/Features";
import HowItWorks from "@/components/landing/HowItWorks";
import Pricing    from "@/components/landing/Pricing";
import FinalCTA   from "@/components/landing/FinalCTA";
import Footer     from "@/components/landing/Footer";

export default function LandingPage() {
  return (
    <>
      <Nav />
      <main style={{ paddingTop: "60px" }}>
        <Hero />
        <StatsStrip />
        <Features />
        <HowItWorks />
        <Pricing />
        <FinalCTA />
      </main>
      <Footer />
    </>
  );
}
