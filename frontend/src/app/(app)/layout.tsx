"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router   = useRouter();

  const handleSignOut = async () => {
    await supabase.auth.signOut();
    router.push("/login");
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* ── Top nav ── */}
      <nav
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 1.75rem",
          height: "48px",
          borderBottom: "1px solid var(--border)",
          background: "var(--bg)",
          flexShrink: 0,
        }}
      >
        {/* Wordmark */}
        <Link
          href="/chat"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.5rem",
            textDecoration: "none",
          }}
        >
          <img src="/logo.png" alt="Garvis" style={{ width: "26px", height: "26px", display: "block" }} />
          <span
            style={{
              fontFamily: "'Instrument Serif', serif",
              fontSize: "1.1rem",
              fontWeight: 400,
              color: "var(--text)",
              letterSpacing: "0.01em",
            }}
          >
            Garvis
          </span>
        </Link>

        {/* Nav links */}
        <div style={{ display: "flex", alignItems: "center", gap: "0.25rem" }}>
          <NavItem href="/chat"      label="CHAT"      active={pathname === "/chat"} />
          <NavItem href="/documents" label="DOCS"      active={pathname === "/documents"} />
          <NavItem href="/settings"  label="SETTINGS"  active={pathname === "/settings"} />

          {/* Divider */}
          <span
            style={{
              display: "inline-block",
              width: "1px",
              height: "16px",
              background: "var(--border2)",
              margin: "0 0.5rem",
            }}
          />

          {/* Sign out */}
          <button
            onClick={handleSignOut}
            style={{
              background: "none",
              border: "none",
              padding: "0.25rem 0.5rem",
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.6rem",
              letterSpacing: "0.12em",
              textTransform: "uppercase",
              color: "var(--text3)",
              cursor: "pointer",
              transition: "color 0.15s",
            }}
            onMouseEnter={(e) => (e.currentTarget.style.color = "var(--text2)")}
            onMouseLeave={(e) => (e.currentTarget.style.color = "var(--text3)")}
          >
            EXIT
          </button>
        </div>
      </nav>

      {/* Page content */}
      <div style={{ flex: 1, minHeight: 0 }}>{children}</div>

      {/* Mini footer */}
      <footer
        style={{
          flexShrink: 0,
          borderTop: "1px solid var(--border)",
          padding: "0.5rem 1.75rem",
          display: "flex",
          alignItems: "center",
          gap: "1.25rem",
          background: "var(--bg)",
        }}
      >
        <span style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.55rem", letterSpacing: "0.08em", color: "var(--text3)" }}>
          © 2026 Garvis
        </span>
        <Link
          href="/privacy"
          style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.55rem", letterSpacing: "0.08em", color: "var(--text3)", textDecoration: "none" }}
          onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text2)")}
          onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text3)")}
        >
          PRIVACY POLICY
        </Link>
        <Link
          href="/terms"
          style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.55rem", letterSpacing: "0.08em", color: "var(--text3)", textDecoration: "none" }}
          onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text2)")}
          onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text3)")}
        >
          TERMS OF SERVICE
        </Link>
      </footer>
    </div>
  );
}

function NavItem({
  href,
  label,
  active,
}: {
  href: string;
  label: string;
  active: boolean;
}) {
  return (
    <Link
      href={href}
      style={{
        padding: "0.25rem 0.625rem",
        fontFamily: "'Space Mono', monospace",
        fontSize: "0.6rem",
        letterSpacing: "0.12em",
        textTransform: "uppercase",
        color: active ? "var(--gold)" : "var(--text3)",
        textDecoration: "none",
        borderBottom: active ? "1px solid var(--gold)" : "1px solid transparent",
        transition: "color 0.15s, border-color 0.15s",
      }}
      onMouseEnter={(e) => {
        if (!active) (e.currentTarget as HTMLElement).style.color = "var(--text2)";
      }}
      onMouseLeave={(e) => {
        if (!active) (e.currentTarget as HTMLElement).style.color = "var(--text3)";
      }}
    >
      {label}
    </Link>
  );
}
