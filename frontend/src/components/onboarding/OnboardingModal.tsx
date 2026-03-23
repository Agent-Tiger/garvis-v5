"use client";

import { useState, useEffect } from "react";
import { BACKEND_URL, getUserId } from "@/lib/utils";

type Step = "welcome" | "connect" | "tips";

interface IntegrationStatus {
  gmail: boolean;
  calendar: boolean;
  notion: boolean;
  slack: boolean;
}

const INTEGRATIONS: { key: keyof IntegrationStatus; label: string; desc: string }[] = [
  { key: "gmail", label: "Gmail", desc: "Read and manage emails by voice" },
  { key: "calendar", label: "Google Calendar", desc: "Check your schedule and create events" },
  { key: "notion", label: "Notion", desc: "Search, read, and create pages" },
  { key: "slack", label: "Slack", desc: "Search messages and send updates" },
];

const TIPS = [
  "Click the mic button to talk to Garvis",
  "Say \"What are my emails?\" to check your inbox",
  "Say \"What's on my calendar today?\" for your schedule",
  "Toggle hands-free mode for continuous conversation",
];

export function OnboardingModal({ onComplete }: { onComplete: () => void }) {
  const [step, setStep] = useState<Step>("welcome");
  const [status, setStatus] = useState<IntegrationStatus>({
    gmail: false,
    calendar: false,
    notion: false,
    slack: false,
  });

  useEffect(() => {
    const userId = getUserId();
    Promise.all(
      INTEGRATIONS.map(({ key }) =>
        fetch(`${BACKEND_URL}/api/${key}/status`, {
          headers: { "x-user-id": userId },
        })
          .then((r) => r.json())
          .then((d) => ({ key, connected: d.connected ?? false }))
          .catch(() => ({ key, connected: false }))
      )
    ).then((results) => {
      const s = { ...status };
      for (const r of results) s[r.key as keyof IntegrationStatus] = r.connected;
      setStatus(s);
    });
  }, []);

  const handleConnect = async (provider: string) => {
    const userId = getUserId();
    try {
      const res = await fetch(`${BACKEND_URL}/api/${provider}/auth`, {
        headers: { "x-user-id": userId },
      });
      if (res.ok) {
        const data = await res.json();
        if (data.auth_url) window.location.href = data.auth_url;
      }
    } catch {
      // silent fail
    }
  };

  const finish = () => {
    localStorage.setItem("garvis_onboarding_complete", "true");
    onComplete();
  };

  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 200,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "rgba(0,0,0,0.6)",
        backdropFilter: "blur(4px)",
      }}
    >
      <div
        style={{
          background: "var(--bg)",
          border: "1px solid var(--border)",
          borderRadius: "12px",
          maxWidth: "440px",
          width: "90%",
          padding: "2rem",
          position: "relative",
        }}
      >
        {/* Progress dots */}
        <div
          style={{
            display: "flex",
            justifyContent: "center",
            gap: "0.5rem",
            marginBottom: "1.75rem",
          }}
        >
          {(["welcome", "connect", "tips"] as Step[]).map((s) => (
            <div
              key={s}
              style={{
                width: "8px",
                height: "8px",
                borderRadius: "50%",
                background: s === step ? "var(--gold)" : "var(--border)",
                transition: "background 0.2s",
              }}
            />
          ))}
        </div>

        {/* ── Step: Welcome ── */}
        {step === "welcome" && (
          <div style={{ textAlign: "center" }}>
            <h2
              style={{
                fontFamily: "'Instrument Serif', serif",
                fontSize: "1.75rem",
                fontWeight: 400,
                color: "var(--text)",
                margin: "0 0 0.75rem",
              }}
            >
              Welcome to Garvis
            </h2>
            <p
              style={{
                fontSize: "0.8rem",
                color: "var(--text2)",
                margin: "0 0 2rem",
                lineHeight: 1.5,
              }}
            >
              Your voice-first AI assistant. Connect your tools to unlock
              Garvis&apos;s full potential.
            </p>
            <button onClick={() => setStep("connect")} style={primaryBtnStyle}>
              Get Started
            </button>
          </div>
        )}

        {/* ── Step: Connect ── */}
        {step === "connect" && (
          <div>
            <h2
              style={{
                fontFamily: "'Instrument Serif', serif",
                fontSize: "1.35rem",
                fontWeight: 400,
                color: "var(--text)",
                margin: "0 0 1.25rem",
                textAlign: "center",
              }}
            >
              Connect Your Tools
            </h2>

            <div style={{ display: "flex", flexDirection: "column", gap: "0.625rem" }}>
              {INTEGRATIONS.map(({ key, label, desc }) => (
                <div
                  key={key}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "0.75rem 1rem",
                    border: "1px solid var(--border)",
                    borderRadius: "var(--radius)",
                    background: status[key] ? "rgba(181,159,74,0.06)" : "var(--surface)",
                  }}
                >
                  <div>
                    <div style={{ fontSize: "0.8rem", color: "var(--text)", marginBottom: "0.15rem" }}>
                      {label}
                    </div>
                    <div style={{ fontSize: "0.65rem", color: "var(--text3)" }}>{desc}</div>
                  </div>
                  {status[key] ? (
                    <span
                      style={{
                        fontFamily: "'Space Mono', monospace",
                        fontSize: "0.55rem",
                        letterSpacing: "0.1em",
                        color: "rgba(52,211,153,0.9)",
                        textTransform: "uppercase",
                      }}
                    >
                      Connected
                    </span>
                  ) : (
                    <button
                      onClick={() => handleConnect(key)}
                      style={{
                        background: "none",
                        border: "1px solid var(--gold-dim)",
                        borderRadius: "var(--radius)",
                        padding: "0.3rem 0.6rem",
                        color: "var(--gold)",
                        fontFamily: "'Space Mono', monospace",
                        fontSize: "0.55rem",
                        letterSpacing: "0.08em",
                        textTransform: "uppercase",
                        cursor: "pointer",
                      }}
                    >
                      Connect
                    </button>
                  )}
                </div>
              ))}
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginTop: "1.5rem",
              }}
            >
              <button
                onClick={() => setStep("tips")}
                style={{
                  background: "none",
                  border: "none",
                  color: "var(--text3)",
                  fontSize: "0.7rem",
                  cursor: "pointer",
                  textDecoration: "underline",
                }}
              >
                Skip for now
              </button>
              <button onClick={() => setStep("tips")} style={primaryBtnStyle}>
                Continue
              </button>
            </div>
          </div>
        )}

        {/* ── Step: Tips ── */}
        {step === "tips" && (
          <div>
            <h2
              style={{
                fontFamily: "'Instrument Serif', serif",
                fontSize: "1.35rem",
                fontWeight: 400,
                color: "var(--text)",
                margin: "0 0 1.25rem",
                textAlign: "center",
              }}
            >
              Quick Tips
            </h2>

            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              {TIPS.map((tip, i) => (
                <div
                  key={i}
                  style={{
                    display: "flex",
                    gap: "0.75rem",
                    alignItems: "flex-start",
                  }}
                >
                  <span
                    style={{
                      fontFamily: "'Space Mono', monospace",
                      fontSize: "0.6rem",
                      color: "var(--gold)",
                      marginTop: "0.1rem",
                      flexShrink: 0,
                    }}
                  >
                    {i + 1}.
                  </span>
                  <span style={{ fontSize: "0.78rem", color: "var(--text2)", lineHeight: 1.4 }}>
                    {tip}
                  </span>
                </div>
              ))}
            </div>

            <div style={{ display: "flex", justifyContent: "center", marginTop: "1.75rem" }}>
              <button onClick={finish} style={primaryBtnStyle}>
                Done
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

const primaryBtnStyle: React.CSSProperties = {
  background: "var(--gold)",
  color: "var(--bg)",
  border: "none",
  borderRadius: "var(--radius)",
  padding: "0.5rem 1.5rem",
  fontFamily: "'Space Mono', monospace",
  fontSize: "0.6rem",
  letterSpacing: "0.1em",
  textTransform: "uppercase",
  cursor: "pointer",
  fontWeight: 600,
};
