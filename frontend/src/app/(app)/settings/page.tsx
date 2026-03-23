"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { useOAuthProvider, type OAuthProvider } from "@/hooks/useOAuthProvider";

/* ── Sub-components ─────────────────────────────────────── */

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <p
      style={{
        fontFamily: "'Space Mono', monospace",
        fontSize: "0.58rem",
        letterSpacing: "0.18em",
        textTransform: "uppercase",
        color: "var(--gold-dim)",
        marginBottom: "1rem",
      }}
    >
      {children}
    </p>
  );
}

interface OAuthSectionProps {
  provider: OAuthProvider;
  label: string;
  connectLabel: string;
  description: string;
  redirectParam: string | null;
}

function OAuthSection({ provider, label, connectLabel, description, redirectParam }: OAuthSectionProps) {
  const { connected, loading, error, connect, disconnect } = useOAuthProvider(provider);
  const isConnected = connected || redirectParam === "connected";

  return (
    <div className="card">
      <SectionLabel>{label}</SectionLabel>

      {redirectParam === "connected" && (
        <p style={{ fontSize: "0.75rem", color: "rgba(52,211,153,0.9)", marginBottom: "0.75rem" }}>
          {label} connected successfully.
        </p>
      )}
      {redirectParam === "error" && (
        <p style={{ fontSize: "0.75rem", color: "#e74c3c", marginBottom: "0.75rem" }}>
          Could not connect {label}. Please try again.
        </p>
      )}
      {error && (
        <p style={{ fontSize: "0.75rem", color: "#e74c3c", marginBottom: "0.75rem" }}>
          {error}
        </p>
      )}

      {loading ? (
        <p style={{ fontSize: "0.8rem", color: "var(--text3)" }}>Checking…</p>
      ) : isConnected ? (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "1rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span
              style={{
                display: "inline-block",
                width: "6px",
                height: "6px",
                borderRadius: "50%",
                background: "rgba(52,211,153,0.9)",
                flexShrink: 0,
              }}
            />
            <span style={{ fontSize: "0.875rem", color: "var(--text)" }}>Connected</span>
          </div>
          <button
            onClick={disconnect}
            style={{
              padding: "0.375rem 0.75rem",
              background: "transparent",
              border: "1px solid var(--border2)",
              borderRadius: "var(--radius)",
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.6rem",
              letterSpacing: "0.1em",
              textTransform: "uppercase",
              color: "var(--text3)",
              cursor: "pointer",
            }}
          >
            Disconnect
          </button>
        </div>
      ) : (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "1rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span
              style={{
                display: "inline-block",
                width: "6px",
                height: "6px",
                borderRadius: "50%",
                background: "var(--border2)",
                flexShrink: 0,
              }}
            />
            <span style={{ fontSize: "0.875rem", color: "var(--text2)" }}>Not connected</span>
          </div>
          <button
            onClick={connect}
            style={{
              padding: "0.375rem 0.75rem",
              background: "transparent",
              border: "1px solid var(--gold-dim)",
              borderRadius: "var(--radius)",
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.6rem",
              letterSpacing: "0.1em",
              textTransform: "uppercase",
              color: "var(--gold)",
              cursor: "pointer",
            }}
          >
            {connectLabel}
          </button>
        </div>
      )}
      <p style={{ marginTop: "0.75rem", fontSize: "0.75rem", color: "var(--text3)" }}>
        {description}
      </p>
    </div>
  );
}

/* ── Page ───────────────────────────────────────────────── */

function SettingsContent() {
  const { user } = useAuth();
  const searchParams = useSearchParams();

  return (
    <main
      style={{
        minHeight: "100%",
        background: "var(--bg)",
        padding: "3rem 2rem",
        maxWidth: "640px",
        margin: "0 auto",
      }}
    >
      {/* Page heading */}
      <div style={{ marginBottom: "2.5rem" }}>
        <h1
          style={{
            fontFamily: "'Instrument Serif', serif",
            fontSize: "1.75rem",
            fontWeight: 400,
            color: "var(--text)",
            margin: 0,
          }}
        >
          Settings
        </h1>
        <p
          style={{
            fontFamily: "'Space Mono', monospace",
            fontSize: "0.58rem",
            letterSpacing: "0.16em",
            textTransform: "uppercase",
            color: "var(--text3)",
            marginTop: "0.375rem",
          }}
        >
          Account
        </p>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>

        {/* ── Account ── */}
        <div className="card">
          <SectionLabel>Account</SectionLabel>
          <p style={{ color: "var(--text)", fontSize: "0.875rem", margin: 0 }}>
            {user?.email ?? "Guest — not signed in"}
          </p>
          {!user && (
            <a
              href="/login"
              style={{
                display: "inline-block",
                marginTop: "0.5rem",
                fontFamily: "'Space Mono', monospace",
                fontSize: "0.6rem",
                letterSpacing: "0.1em",
                textTransform: "uppercase",
                color: "var(--gold)",
                textDecoration: "underline",
                textUnderlineOffset: "3px",
              }}
            >
              Sign in →
            </a>
          )}
        </div>

        {/* ── Integrations ── */}
        <OAuthSection
          provider="gmail"
          label="Gmail"
          connectLabel="Connect Gmail"
          description="Let Garvis read and send emails on your behalf."
          redirectParam={searchParams?.get("gmail") ?? null}
        />
        <OAuthSection
          provider="calendar"
          label="Google Calendar"
          connectLabel="Connect Calendar"
          description="Let Garvis read your schedule and create calendar events."
          redirectParam={searchParams?.get("calendar") ?? null}
        />
        <OAuthSection
          provider="notion"
          label="Notion"
          connectLabel="Connect Notion"
          description="Let Garvis search your Notion pages and databases."
          redirectParam={searchParams?.get("notion") ?? null}
        />

      </div>
    </main>
  );
}

export default function SettingsPage() {
  return (
    <Suspense>
      <SettingsContent />
    </Suspense>
  );
}
