import Link from "next/link";

export default function Hero() {
  return (
    <section
      style={{
        position: "relative",
        height: "100vh",
        minHeight: "640px",
        overflow: "hidden",
        background: "var(--bg)",
        display: "flex",
        alignItems: "center",
      }}
    >
      {/* Background layers */}
      <div className="hero-glow" />
      <div className="grain-overlay" />

      {/* Content */}
      <div
        style={{
          position: "relative",
          zIndex: 1,
          maxWidth: "1100px",
          margin: "0 auto",
          padding: "0 2.5rem",
          width: "100%",
        }}
      >
        {/* Eyebrow */}
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.75rem",
            marginBottom: "2rem",
            animation: "fade-in 0.7s ease-out 0ms both",
          }}
        >
          <span
            style={{
              display: "inline-block",
              width: "6px",
              height: "6px",
              borderRadius: "50%",
              background: "var(--gold)",
              flexShrink: 0,
            }}
          />
          <span className="label-gold" style={{ letterSpacing: "0.2em" }}>
            VOICE · AI · LEARNING COMPANION
          </span>
        </div>

        {/* Headline */}
        <h1
          style={{
            fontFamily: "'Instrument Serif', serif",
            fontSize: "clamp(2.75rem, 6.5vw, 5.5rem)",
            fontWeight: 400,
            color: "var(--text)",
            lineHeight: 1.06,
            letterSpacing: "-0.02em",
            maxWidth: "820px",
            margin: "0 0 1.75rem",
            animation: "fade-in 0.7s ease-out 120ms both",
          }}
        >
          The knowledge you need.<br />
          <em style={{ fontStyle: "italic", color: "var(--text)" }}>Delivered naturally.</em>
        </h1>

        {/* Sub-copy */}
        <p
          style={{
            fontFamily: "'Inter', sans-serif",
            fontSize: "1.1rem",
            color: "var(--text2)",
            maxWidth: "520px",
            lineHeight: 1.7,
            margin: "0 0 2.5rem",
            animation: "fade-in 0.7s ease-out 240ms both",
          }}
        >
          Ask any question by voice. Garvis searches the web, reads your documents,
          and responds like a brilliant friend — in under 3 seconds.
        </p>

        {/* CTA row */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.875rem",
            flexWrap: "wrap",
            animation: "fade-in 0.7s ease-out 360ms both",
          }}
        >
          <Link
            href="/login?signup=true"
            className="btn-primary"
            style={{ padding: "0.8rem 2rem", fontSize: "0.72rem", textDecoration: "none" }}
          >
            Get started free
          </Link>
          <Link
            href="/login"
            className="btn-ghost"
            style={{ padding: "0.8rem 2rem", fontSize: "0.72rem", textDecoration: "none" }}
          >
            Sign in
          </Link>
        </div>

        {/* Waveform decoration */}
        <div
          className="waveform-bars"
          style={{ marginTop: "3.5rem", animation: "fade-in 0.7s ease-out 520ms both" }}
        >
          {[...Array(7)].map((_, i) => (
            <div key={i} className="waveform-bar" />
          ))}
        </div>

        {/* Stat hint below waveform */}
        <p
          className="label"
          style={{
            marginTop: "1rem",
            animation: "fade-in 0.7s ease-out 640ms both",
            color: "var(--text3)",
          }}
        >
          &lt; 3 sec first response · hands-free mode · long-term memory
        </p>
      </div>

      {/* Scroll indicator */}
      <div
        style={{
          position: "absolute",
          bottom: "2.5rem",
          left: "50%",
          transform: "translateX(-50%)",
          animation: "fade-in 0.6s ease-out 2s both",
          opacity: 0,
        }}
      >
        <ChevronDown />
      </div>
    </section>
  );
}

function ChevronDown() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 20 20"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ color: "var(--text3)", display: "block" }}
    >
      <path
        d="M5 7.5L10 12.5L15 7.5"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
