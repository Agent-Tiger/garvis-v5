export default function Footer() {
  return (
    <footer
      style={{
        background: "var(--bg)",
        borderTop: "1px solid var(--border)",
        padding: "2.5rem 2.5rem 2rem",
      }}
    >
      <div
        style={{
          maxWidth: "1100px",
          margin: "0 auto",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "1.25rem",
        }}
      >
        {/* Wordmark */}
        <span style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <img src="/logo.png" alt="Garvis" style={{ width: "26px", height: "26px", display: "block" }} />
          <span
            style={{
              fontFamily: "'Instrument Serif', serif",
              fontSize: "1.3rem",
              fontWeight: 400,
              color: "var(--text)",
              letterSpacing: "0.01em",
            }}
          >
            Garvis
          </span>
        </span>

        {/* Nav links */}
        <div style={{ display: "flex", gap: "1.75rem" }}>
          {[
            { label: "Features", href: "#features" },
            { label: "Pricing",  href: "#pricing"  },
            { label: "Sign in",  href: "/login"     },
            { label: "Privacy",  href: "/privacy"   },
            { label: "Terms",    href: "/terms"     },
          ].map(({ label, href }) => (
            <a
              key={label}
              href={href}
              className="label"
              style={{
                textDecoration: "none",
                transition: "color 0.15s",
              }}
              onMouseEnter={(e) =>
                ((e.currentTarget as HTMLElement).style.color = "var(--text2)")
              }
              onMouseLeave={(e) =>
                ((e.currentTarget as HTMLElement).style.color = "")
              }
            >
              {label}
            </a>
          ))}
        </div>
      </div>

      {/* Bottom row */}
      <div
        style={{
          maxWidth: "1100px",
          margin: "1.5rem auto 0",
          paddingTop: "1.5rem",
          borderTop: "1px solid var(--border)",
          display: "flex",
          justifyContent: "space-between",
          flexWrap: "wrap",
          gap: "0.5rem",
        }}
      >
        <span className="label" style={{ color: "var(--text3)" }}>
          © 2026 Garvis
        </span>
        <span style={{ display: "flex", gap: "1.25rem" }}>
          <a href="/privacy" className="label" style={{ color: "var(--text3)", textDecoration: "none" }}>
            Privacy Policy
          </a>
          <a href="/terms" className="label" style={{ color: "var(--text3)", textDecoration: "none" }}>
            Terms of Service
          </a>
          <span className="label" style={{ color: "var(--text3)" }}>
            Built with Gemini, Deepgram &amp; Cartesia
          </span>
        </span>
      </div>
    </footer>
  );
}
