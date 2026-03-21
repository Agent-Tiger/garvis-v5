"use client";

import Link from "next/link";
import { useInView } from "@/hooks/useInView";

const FREE_FEATURES = [
  "20 min voice / day",
  "Web search",
  "Basic memory",
  "1 document upload",
];

const PRO_FEATURES = [
  "300 min voice / month",
  "50 document uploads",
  "Long-term memory",
  "Financial data",
  "Priority response",
];

export default function Pricing() {
  const [ref, inView] = useInView<HTMLDivElement>({ threshold: 0.15 });

  return (
    <section id="pricing" className="landing-section" style={{ background: "var(--bg)" }}>
      <div style={{ maxWidth: "800px", margin: "0 auto", padding: "0 2.5rem" }}>
        {/* Section label */}
        <span
          className="label"
          style={{ display: "block", textAlign: "center", marginBottom: "1.25rem", letterSpacing: "0.2em" }}
        >
          Pricing
        </span>

        {/* Heading */}
        <h2
          style={{
            fontFamily: "'Instrument Serif', serif",
            fontSize: "clamp(1.75rem, 3.5vw, 2.75rem)",
            fontWeight: 400,
            color: "var(--text)",
            textAlign: "center",
            lineHeight: 1.15,
            letterSpacing: "-0.01em",
            margin: "0 0 4rem",
          }}
        >
          Start free. Go deeper when ready.
        </h2>

        {/* Cards */}
        <div
          ref={ref}
          className="reveal-group pricing-grid"
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            gap: "1.5rem",
          }}
        >
          {/* Free */}
          <div
            className={`card reveal ${inView ? "in-view" : ""}`}
            style={{ padding: "2rem", display: "flex", flexDirection: "column", gap: 0 }}
          >
            <span className="label" style={{ marginBottom: "1.25rem", display: "block" }}>
              Free
            </span>
            <div style={{ marginBottom: "2rem" }}>
              <span
                style={{
                  fontFamily: "'Instrument Serif', serif",
                  fontSize: "3rem",
                  color: "var(--text)",
                  lineHeight: 1,
                }}
              >
                $0
              </span>
              <span className="label" style={{ marginLeft: "0.375rem" }}>
                forever
              </span>
            </div>
            <FeatureList features={FREE_FEATURES} />
            <div style={{ marginTop: "auto", paddingTop: "2rem" }}>
              <Link
                href="/login?signup=true"
                className="btn-ghost"
                style={{
                  display: "block",
                  width: "100%",
                  textAlign: "center",
                  textDecoration: "none",
                  fontSize: "0.68rem",
                  padding: "0.75rem",
                }}
              >
                Get started free
              </Link>
            </div>
          </div>

          {/* Pro */}
          <div
            className={`card-gold reveal ${inView ? "in-view" : ""}`}
            style={{ padding: "2rem", display: "flex", flexDirection: "column", position: "relative" }}
          >
            {/* PRO badge */}
            <span
              style={{
                position: "absolute",
                top: "1.5rem",
                right: "1.5rem",
                fontFamily: "'Space Mono', monospace",
                fontSize: "0.55rem",
                fontWeight: 700,
                letterSpacing: "0.18em",
                textTransform: "uppercase",
                background: "var(--gold)",
                color: "var(--bg)",
                padding: "0.2rem 0.55rem",
                borderRadius: "1px",
              }}
            >
              PRO
            </span>

            <span className="label-gold" style={{ marginBottom: "1.25rem", display: "block" }}>
              Pro
            </span>
            <div style={{ marginBottom: "2rem" }}>
              <span
                style={{
                  fontFamily: "'Instrument Serif', serif",
                  fontSize: "3rem",
                  color: "var(--gold)",
                  lineHeight: 1,
                }}
              >
                $15
              </span>
              <span className="label" style={{ marginLeft: "0.375rem" }}>
                / month
              </span>
            </div>
            <FeatureList features={PRO_FEATURES} gold />
            <div style={{ marginTop: "auto", paddingTop: "2rem" }}>
              <Link
                href="/login?signup=true"
                className="btn-primary"
                style={{
                  display: "block",
                  width: "100%",
                  textAlign: "center",
                  textDecoration: "none",
                  fontSize: "0.68rem",
                  padding: "0.75rem",
                }}
              >
                Upgrade to Pro
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function FeatureList({ features, gold = false }: { features: string[]; gold?: boolean }) {
  return (
    <ul
      style={{
        listStyle: "none",
        padding: 0,
        margin: 0,
        display: "flex",
        flexDirection: "column",
        gap: "0.625rem",
      }}
    >
      {features.map((f) => (
        <li
          key={f}
          style={{
            fontFamily: "'Space Mono', monospace",
            fontSize: "0.63rem",
            color: gold ? "var(--text2)" : "var(--text2)",
            letterSpacing: "0.04em",
            display: "flex",
            alignItems: "center",
            gap: "0.625rem",
          }}
        >
          <span
            style={{
              display: "inline-block",
              width: "4px",
              height: "4px",
              borderRadius: "50%",
              background: gold ? "var(--gold-dim)" : "var(--border2)",
              flexShrink: 0,
            }}
          />
          {f}
        </li>
      ))}
    </ul>
  );
}
