"use client";

import Link from "next/link";
import { useInView } from "@/hooks/useInView";

export default function FinalCTA() {
  const [ref, inView] = useInView<HTMLDivElement>({ threshold: 0.2 });

  return (
    <section
      className="landing-section"
      style={{ background: "var(--surface)", position: "relative", overflow: "hidden" }}
    >
      {/* Grain texture */}
      <div className="grain-overlay" />

      {/* Subtle centered glow */}
      <div
        style={{
          position: "absolute",
          top: "50%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          width: "500px",
          height: "500px",
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(181,159,74,0.06) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />

      {/* Content */}
      <div
        ref={ref}
        className="reveal-group"
        style={{
          position: "relative",
          zIndex: 1,
          textAlign: "center",
          maxWidth: "640px",
          margin: "0 auto",
          padding: "0 2.5rem",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 0,
        }}
      >
        {/* Eyebrow */}
        <span
          className={`label-gold reveal ${inView ? "in-view" : ""}`}
          style={{ display: "block", marginBottom: "1.75rem", letterSpacing: "0.22em" }}
        >
          Ready to start
        </span>

        {/* Headline */}
        <h2
          className={`reveal ${inView ? "in-view" : ""}`}
          style={{
            fontFamily: "'Instrument Serif', serif",
            fontSize: "clamp(2.25rem, 5vw, 3.75rem)",
            fontWeight: 400,
            color: "var(--text)",
            lineHeight: 1.1,
            letterSpacing: "-0.015em",
            margin: "0 0 2.75rem",
          }}
        >
          Your most brilliant friend,
          <br />
          <em style={{ fontStyle: "italic" }}>in your pocket.</em>
        </h2>

        {/* CTA */}
        <Link
          href="/login?signup=true"
          className={`btn-primary reveal ${inView ? "in-view" : ""}`}
          style={{
            padding: "0.9rem 2.5rem",
            fontSize: "0.75rem",
            letterSpacing: "0.14em",
            textDecoration: "none",
          }}
        >
          Get started free
        </Link>

        {/* Fine print */}
        <p
          className={`label reveal ${inView ? "in-view" : ""}`}
          style={{ marginTop: "1.25rem", color: "var(--text3)" }}
        >
          No credit card required · Free plan available forever
        </p>
      </div>
    </section>
  );
}
