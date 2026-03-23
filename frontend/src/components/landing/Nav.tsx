"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";

export default function Nav() {
  const [scrolled, setScrolled] = useState(false);
  const { user, loading } = useAuth();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 50);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <nav className={`nav-landing${scrolled ? " nav-scrolled" : ""}`}>
      {/* Wordmark */}
      <Link
        href="/"
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.5rem",
          textDecoration: "none",
          flexShrink: 0,
        }}
      >
        <img src="/logo.png" alt="Garvis" style={{ width: "28px", height: "28px", display: "block" }} />
        <span
          style={{
            fontFamily: "'Instrument Serif', serif",
            fontSize: "1.25rem",
            fontWeight: 400,
            color: "var(--text)",
            letterSpacing: "0.01em",
          }}
        >
          Garvis
        </span>
      </Link>

      {/* Center anchor links */}
      <div className="nav-links" style={{ display: "flex", gap: "2rem" }}>
        {[
          { label: "Features", href: "#features" },
          { label: "Pricing",  href: "#pricing"  },
        ].map(({ label, href }) => (
          <a
            key={label}
            href={href}
            style={{
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.62rem",
              letterSpacing: "0.14em",
              textTransform: "uppercase",
              color: "var(--text3)",
              textDecoration: "none",
              transition: "color 0.15s",
            }}
            onMouseEnter={(e) =>
              ((e.currentTarget as HTMLElement).style.color = "var(--text2)")
            }
            onMouseLeave={(e) =>
              ((e.currentTarget as HTMLElement).style.color = "var(--text3)")
            }
          >
            {label}
          </a>
        ))}
      </div>

      {/* Right CTA — hidden while auth is resolving to avoid hydration flicker */}
      <div style={{ display: "flex", alignItems: "center", gap: "0.625rem", flexShrink: 0, minWidth: "160px", justifyContent: "flex-end" }}>
        {!loading && (
          user ? (
            <Link href="/chat" className="btn-primary" style={{ fontSize: "0.62rem", padding: "0.5rem 1.125rem", textDecoration: "none" }}>
              Go to app →
            </Link>
          ) : (
            <>
              <Link
                href="/login"
                className="btn-ghost"
                style={{ fontSize: "0.62rem", padding: "0.5rem 1.125rem", textDecoration: "none" }}
              >
                Sign in
              </Link>
              <Link
                href="/login?signup=true"
                className="btn-primary"
                style={{ fontSize: "0.62rem", padding: "0.5rem 1.125rem", textDecoration: "none" }}
              >
                Get started
              </Link>
            </>
          )
        )}
      </div>
    </nav>
  );
}
