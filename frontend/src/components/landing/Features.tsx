"use client";

import { useInView } from "@/hooks/useInView";

interface Feature {
  number: string;
  label: string;
  headline: string;
  body: string;
  side: "left" | "right";
  visual: React.ReactNode;
}

const FEATURES: Feature[] = [
  {
    number: "01",
    label: "Web Search",
    headline: "Current answers, not static knowledge",
    body: "Garvis searches the web in real time using Tavily and Exa. Ask about today's news, current research, or any evolving topic — and get an answer that's actually up to date, not frozen at a training cutoff.",
    side: "left",
    visual: <GlobeVisual />,
  },
  {
    number: "02",
    label: "Document Intelligence",
    headline: "Your files, answered naturally",
    body: "Upload PDFs, text files, or Word documents. Ask questions in plain speech. Garvis chunks and embeds your content into a personal vector store, then retrieves the most relevant passages for every query.",
    side: "right",
    visual: <DocsVisual />,
  },
  {
    number: "03",
    label: "Memory & Personalization",
    headline: "It remembers, so you don't have to",
    body: "After each conversation, Garvis extracts key facts about you — your goals, context, and preferences — and stores them as vector embeddings. Every session picks up exactly where the last left off.",
    side: "left",
    visual: <MemoryVisual />,
  },
];

export default function Features() {
  return (
    <section id="features" className="landing-section" style={{ background: "var(--bg)" }}>
      <div style={{ maxWidth: "1100px", margin: "0 auto", padding: "0 2.5rem" }}>
        {/* Section label */}
        <span
          className="label"
          style={{ display: "block", marginBottom: "5rem", letterSpacing: "0.2em" }}
        >
          What Garvis does
        </span>

        {/* Feature blocks */}
        <div style={{ display: "flex", flexDirection: "column", gap: "6rem" }}>
          {FEATURES.map((f) => (
            <FeatureBlock key={f.number} feature={f} />
          ))}
        </div>
      </div>
    </section>
  );
}

function FeatureBlock({ feature }: { feature: Feature }) {
  const [ref, inView] = useInView<HTMLDivElement>({ threshold: 0.15 });
  const isRight = feature.side === "right";

  return (
    <div
      ref={ref}
      className="feature-grid"
      style={{
        display: "grid",
        gridTemplateColumns: "1fr 1fr",
        gap: "4rem",
        alignItems: "center",
      }}
    >
      {/* Text — order flips for right-side layout */}
      <div
        className={`reveal ${isRight ? "from-right" : "from-left"} ${inView ? "in-view" : ""}`}
        style={{ order: isRight ? 2 : 1 }}
      >
        {/* Number + label */}
        <div
          style={{ display: "flex", alignItems: "center", gap: "0.875rem", marginBottom: "1.5rem" }}
        >
          <span
            style={{
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.62rem",
              color: "var(--gold-dim)",
              letterSpacing: "0.2em",
            }}
          >
            {feature.number}
          </span>
          <span
            style={{
              display: "inline-block",
              width: "24px",
              height: "1px",
              background: "var(--border2)",
            }}
          />
          <span className="label-gold" style={{ letterSpacing: "0.16em" }}>
            {feature.label}
          </span>
        </div>

        {/* Headline */}
        <h2
          style={{
            fontFamily: "'Instrument Serif', serif",
            fontSize: "clamp(1.75rem, 3vw, 2.5rem)",
            fontWeight: 400,
            color: "var(--text)",
            lineHeight: 1.15,
            letterSpacing: "-0.01em",
            margin: "0 0 1.25rem",
          }}
        >
          {feature.headline}
        </h2>

        {/* Body */}
        <p
          style={{
            fontFamily: "'Inter', sans-serif",
            fontSize: "0.95rem",
            color: "var(--text2)",
            lineHeight: 1.75,
            margin: 0,
          }}
        >
          {feature.body}
        </p>
      </div>

      {/* Visual */}
      <div
        className={`reveal ${isRight ? "from-left" : "from-right"} ${inView ? "in-view" : ""}`}
        style={{ order: isRight ? 1 : 2, transitionDelay: "80ms" }}
      >
        {feature.visual}
      </div>
    </div>
  );
}

/* ── Visual panels ─────────────────────────────────────────── */

function GlobeVisual() {
  return (
    <div
      style={{
        height: "300px",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius)",
        background:
          "radial-gradient(ellipse at 30% 60%, rgba(181,159,74,0.1) 0%, transparent 55%), var(--surface)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        overflow: "hidden",
        position: "relative",
      }}
    >
      {/* Decorative grid lines */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "linear-gradient(var(--border) 1px, transparent 1px), linear-gradient(90deg, var(--border) 1px, transparent 1px)",
          backgroundSize: "40px 40px",
          opacity: 0.5,
        }}
      />
      <GlobeIcon />
    </div>
  );
}

function DocsVisual() {
  return (
    <div
      style={{
        height: "300px",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius)",
        background:
          "linear-gradient(135deg, rgba(181,159,74,0.07) 0%, transparent 50%), var(--surface)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        position: "relative",
        overflow: "hidden",
      }}
    >
      {/* Stacked doc lines decoration */}
      <div style={{ position: "absolute", left: "2rem", right: "2rem", bottom: "2rem" }}>
        {[80, 65, 50, 38].map((w, i) => (
          <div
            key={i}
            style={{
              height: "2px",
              width: `${w}%`,
              background: "var(--border2)",
              marginBottom: "10px",
              borderRadius: "1px",
            }}
          />
        ))}
      </div>
      <DocsIcon />
    </div>
  );
}

function MemoryVisual() {
  return (
    <div
      style={{
        height: "300px",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius)",
        background: "var(--surface)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        position: "relative",
        overflow: "hidden",
      }}
    >
      {/* Concentric rings */}
      {[200, 140, 90, 50].map((size, i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            width: size,
            height: size,
            borderRadius: "50%",
            border: `1px solid ${i === 0 ? "var(--border)" : i === 1 ? "var(--border2)" : "var(--gold-dim)"}`,
            opacity: i === 3 ? 0.6 : 0.35,
          }}
        />
      ))}
      <MemoryIcon />
    </div>
  );
}

/* ── SVG Icons ─────────────────────────────────────────────── */

function GlobeIcon() {
  return (
    <svg
      width="48"
      height="48"
      viewBox="0 0 24 24"
      fill="none"
      stroke="var(--gold)"
      strokeWidth="1"
      strokeLinecap="round"
      strokeLinejoin="round"
      style={{ position: "relative", zIndex: 1, opacity: 0.7 }}
    >
      <circle cx="12" cy="12" r="10" />
      <line x1="2"  y1="12" x2="22" y2="12" />
      <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
    </svg>
  );
}

function DocsIcon() {
  return (
    <svg
      width="48"
      height="48"
      viewBox="0 0 24 24"
      fill="none"
      stroke="var(--gold)"
      strokeWidth="1"
      strokeLinecap="round"
      strokeLinejoin="round"
      style={{ position: "relative", zIndex: 1, opacity: 0.7 }}
    >
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
      <line x1="16" y1="13" x2="8"  y2="13" />
      <line x1="16" y1="17" x2="8"  y2="17" />
      <polyline points="10 9 9 9 8 9" />
    </svg>
  );
}

function MemoryIcon() {
  return (
    <svg
      width="40"
      height="40"
      viewBox="0 0 24 24"
      fill="none"
      stroke="var(--gold)"
      strokeWidth="1"
      strokeLinecap="round"
      strokeLinejoin="round"
      style={{ position: "relative", zIndex: 1, opacity: 0.8 }}
    >
      <circle cx="12" cy="12" r="3" />
      <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83" />
    </svg>
  );
}
