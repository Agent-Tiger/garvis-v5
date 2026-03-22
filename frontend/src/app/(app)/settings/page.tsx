"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { useOAuthProvider, type OAuthProvider } from "@/hooks/useOAuthProvider";
import { BACKEND_URL, getUserId } from "@/lib/utils";

const PRO_PRICE_ID = process.env.NEXT_PUBLIC_STRIPE_PRO_PRICE_ID ?? "";

interface UsageData {
  plan: string;
  voice_seconds_used: number;
  voice_seconds_limit: number;
  doc_count: number;
  doc_limit: number;
  reset_at?: string;
}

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

function UsageBar({ used, limit }: { used: number; limit: number }) {
  const pct = Math.min(100, (used / limit) * 100);
  const warn = pct > 80;
  return (
    <div
      style={{
        height: "2px",
        background: "var(--border2)",
        borderRadius: "1px",
        overflow: "hidden",
        marginTop: "0.5rem",
      }}
    >
      <div
        style={{
          height: "100%",
          width: `${pct}%`,
          background: warn ? "#c0392b" : "var(--gold)",
          borderRadius: "1px",
          transition: "width 0.6s ease",
        }}
      />
    </div>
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
  const [upgrading,    setUpgrading]    = useState(false);
  const [error,        setError]        = useState<string | null>(null);
  const [usage,        setUsage]        = useState<UsageData | null>(null);
  const [usageLoading, setUsageLoading] = useState(true);

  useEffect(() => {
    async function fetchUsage() {
      try {
        const userId = getUserId();
        const res = await fetch(`${BACKEND_URL}/api/billing/usage`, {
          headers: { "x-user-id": userId },
        });
        if (res.ok) setUsage(await res.json());
      } catch { /* optional */ }
      finally { setUsageLoading(false); }
    }
    fetchUsage();
  }, []);

  async function handleUpgrade() {
    if (!PRO_PRICE_ID) { setError("Billing not configured."); return; }
    setUpgrading(true);
    setError(null);
    try {
      const res = await fetch(`${BACKEND_URL}/api/billing/checkout`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          price_id:    PRO_PRICE_ID,
          success_url: `${window.location.origin}/settings?upgraded=1`,
          cancel_url:  `${window.location.origin}/settings`,
        }),
      });
      if (!res.ok) throw new Error();
      const { url } = await res.json();
      window.location.href = url;
    } catch {
      setError("Could not start checkout. Please try again.");
      setUpgrading(false);
    }
  }

  const isPro = usage?.plan === "pro";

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
          Account & billing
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

        {/* ── Plan ── */}
        <div className="card">
          <SectionLabel>Plan</SectionLabel>

          <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "1rem" }}>
            <div>
              <p
                style={{
                  fontFamily: "'Instrument Serif', serif",
                  fontSize: "1.25rem",
                  color: isPro ? "var(--gold)" : "var(--text)",
                  margin: 0,
                  textTransform: "capitalize",
                }}
              >
                {usage ? `${usage.plan} plan` : "Free plan"}
              </p>
              <p style={{ fontSize: "0.8rem", color: "var(--text2)", marginTop: "0.25rem" }}>
                {isPro
                  ? "300 min voice/month · 50 documents"
                  : "20 min voice/day · Web search"}
              </p>
            </div>

            {!isPro && (
              <button
                onClick={handleUpgrade}
                disabled={upgrading}
                style={{
                  flexShrink: 0,
                  padding: "0.5rem 1rem",
                  background: "var(--gold)",
                  border: "none",
                  borderRadius: "var(--radius)",
                  fontFamily: "'Space Mono', monospace",
                  fontSize: "0.62rem",
                  fontWeight: 700,
                  letterSpacing: "0.1em",
                  textTransform: "uppercase",
                  color: "var(--bg)",
                  cursor: upgrading ? "not-allowed" : "pointer",
                  opacity: upgrading ? 0.6 : 1,
                  transition: "opacity 0.15s",
                }}
              >
                {upgrading ? "Redirecting…" : "Upgrade"}
              </button>
            )}
          </div>

          {error && (
            <p style={{ marginTop: "0.75rem", fontSize: "0.75rem", color: "#e74c3c" }}>
              {error}
            </p>
          )}

          {/* Usage bars */}
          {!usageLoading && usage && (
            <div style={{ marginTop: "1.5rem", display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                  <span className="label">Voice</span>
                  <span style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.62rem", color: "var(--text2)" }}>
                    {Math.round(usage.voice_seconds_used / 60)} /{" "}
                    {Math.round(usage.voice_seconds_limit / 60)} min
                    {isPro ? " · month" : " · today"}
                  </span>
                </div>
                <UsageBar used={usage.voice_seconds_used} limit={usage.voice_seconds_limit} />
              </div>

              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                  <span className="label">Documents</span>
                  <span style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.62rem", color: "var(--text2)" }}>
                    {usage.doc_count} / {usage.doc_limit} uploaded
                  </span>
                </div>
                <UsageBar used={usage.doc_count} limit={usage.doc_limit} />
              </div>

              {usage.reset_at && (
                <p className="label" style={{ marginTop: "0.25rem" }}>
                  Resets {new Date(usage.reset_at).toLocaleDateString()}
                </p>
              )}
            </div>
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
        <OAuthSection
          provider="slack"
          label="Slack"
          connectLabel="Connect Slack"
          description="Let Garvis search your Slack messages and post to channels."
          redirectParam={searchParams?.get("slack") ?? null}
        />

        {/* ── Pricing tiers ── */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>

          {/* Free */}
          <div
            style={{
              background: "var(--surface)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius)",
              padding: "1.25rem",
            }}
          >
            <p className="label" style={{ marginBottom: "0.75rem" }}>Free</p>
            <p style={{ fontFamily: "'Instrument Serif', serif", fontSize: "1.5rem", color: "var(--text)", margin: 0 }}>
              $0
            </p>
            <ul style={{ marginTop: "0.875rem", padding: 0, listStyle: "none", display: "flex", flexDirection: "column", gap: "0.375rem" }}>
              {["20 min voice / day", "Web search"].map((f) => (
                <li key={f} style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.62rem", color: "var(--text2)", letterSpacing: "0.04em" }}>
                  — {f}
                </li>
              ))}
            </ul>
          </div>

          {/* Pro */}
          <div
            style={{
              background: "var(--surface)",
              border: "1px solid var(--gold-dim)",
              borderRadius: "var(--radius)",
              padding: "1.25rem",
              position: "relative",
              boxShadow: "0 0 24px var(--gold-glow)",
            }}
          >
            <span
              style={{
                position: "absolute",
                top: "-1px",
                right: "1rem",
                background: "var(--gold)",
                color: "var(--bg)",
                fontFamily: "'Space Mono', monospace",
                fontSize: "0.55rem",
                fontWeight: 700,
                letterSpacing: "0.12em",
                textTransform: "uppercase",
                padding: "0.2rem 0.5rem",
                borderRadius: "0 0 var(--radius) var(--radius)",
              }}
            >
              PRO
            </span>
            <p className="label-gold" style={{ marginBottom: "0.75rem" }}>Pro</p>
            <p style={{ fontFamily: "'Instrument Serif', serif", fontSize: "1.5rem", color: "var(--gold)", margin: 0 }}>
              $15
              <span style={{ fontFamily: "'Inter', sans-serif", fontSize: "0.8rem", color: "var(--text2)", fontWeight: 400, marginLeft: "0.25rem" }}>
                / mo
              </span>
            </p>
            <ul style={{ marginTop: "0.875rem", padding: 0, listStyle: "none", display: "flex", flexDirection: "column", gap: "0.375rem" }}>
              {["300 min voice / month", "50 document uploads", "Long-term memory", "Financial data"].map((f) => (
                <li key={f} style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.62rem", color: "var(--text2)", letterSpacing: "0.04em" }}>
                  — {f}
                </li>
              ))}
            </ul>
          </div>
        </div>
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
