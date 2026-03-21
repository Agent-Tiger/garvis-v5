"use client";

import { useInView } from "@/hooks/useInView";

const STEPS = [
  {
    number: "01",
    label: "Speak",
    headline: "Ask anything by voice",
    body: "Hold to record, or flip on hands-free mode and just speak naturally. Garvis hears you instantly via Deepgram nova-2.",
  },
  {
    number: "02",
    label: "Garvis thinks",
    headline: "Search · remember · reason",
    body: "Web search, document retrieval, and long-term memory run in parallel. Intent classification routes your question to the right tools in milliseconds.",
  },
  {
    number: "03",
    label: "Hear the answer",
    headline: "A natural voice responds",
    body: "Gemini 2.5 Flash crafts the response. Cartesia renders it as natural audio. First sound plays in under 3 seconds.",
  },
];

export default function HowItWorks() {
  const [ref, inView] = useInView<HTMLDivElement>({ threshold: 0.1 });

  return (
    <section className="landing-section" style={{ background: "var(--surface)" }}>
      <div style={{ maxWidth: "1100px", margin: "0 auto", padding: "0 2.5rem" }}>
        {/* Section label */}
        <span
          className="label"
          style={{ display: "block", marginBottom: "5rem", letterSpacing: "0.2em" }}
        >
          How it works
        </span>

        {/* Steps grid */}
        <div
          ref={ref}
          className="reveal-group howitworks-grid"
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr 1fr",
            gap: 0,
            position: "relative",
          }}
        >
          {/* Connector line */}
          <div
            style={{
              position: "absolute",
              top: "1.4rem", // vertically centered with 2.8rem circle / 2
              left: "calc(100% / 6)",
              right: "calc(100% / 6)",
              height: "1px",
              background:
                "linear-gradient(to right, transparent, var(--border2), var(--gold-dim), var(--border2), transparent)",
              zIndex: 0,
            }}
          />

          {STEPS.map((step, i) => (
            <div
              key={step.number}
              className={`reveal ${inView ? "in-view" : ""}`}
              style={{
                position: "relative",
                zIndex: 1,
                padding: "0 2.5rem",
                textAlign: "center",
                borderRight: i < STEPS.length - 1 ? "1px solid var(--border)" : "none",
              }}
            >
              {/* Step circle */}
              <div
                style={{
                  width: "2.8rem",
                  height: "2.8rem",
                  borderRadius: "50%",
                  border: `1px solid ${i === 1 ? "var(--gold-dim)" : "var(--border2)"}`,
                  background: i === 1 ? "rgba(181,159,74,0.07)" : "var(--bg)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  margin: "0 auto 2rem",
                }}
              >
                <span
                  style={{
                    fontFamily: "'Space Mono', monospace",
                    fontSize: "0.58rem",
                    letterSpacing: "0.12em",
                    color: i === 1 ? "var(--gold)" : "var(--text3)",
                  }}
                >
                  {step.number}
                </span>
              </div>

              {/* Label */}
              <span
                className={i === 1 ? "label-gold" : "label"}
                style={{ display: "block", marginBottom: "1rem", letterSpacing: "0.16em" }}
              >
                {step.label.toUpperCase()}
              </span>

              {/* Headline */}
              <h3
                style={{
                  fontFamily: "'Instrument Serif', serif",
                  fontSize: "1.4rem",
                  fontWeight: 400,
                  color: "var(--text)",
                  lineHeight: 1.2,
                  margin: "0 0 1rem",
                }}
              >
                {step.headline}
              </h3>

              {/* Body */}
              <p
                style={{
                  fontFamily: "'Inter', sans-serif",
                  fontSize: "0.88rem",
                  color: "var(--text2)",
                  lineHeight: 1.7,
                  margin: 0,
                }}
              >
                {step.body}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
