"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";

export default function LoginPage() {
  const router = useRouter();
  const { signInWithGoogle, signInWithEmail, signUpWithEmail } = useAuth();
  const [isSignUp, setIsSignUp] = useState(false);
  const [email,    setEmail]    = useState("");
  const [password, setPassword] = useState("");
  const [error,    setError]    = useState("");
  const [loading,  setLoading]  = useState(false);

  const handleGoogle = async () => {
    setLoading(true);
    await signInWithGoogle();
  };

  const handleEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    const fn = isSignUp ? signUpWithEmail : signInWithEmail;
    const { error } = await fn(email, password);
    if (error) {
      setError(error.message);
      setLoading(false);
    } else {
      router.push("/chat");
    }
  };

  return (
    <div
      style={{
        display: "flex",
        minHeight: "100vh",
        background: "var(--bg)",
        overflow: "hidden",
      }}
    >
      {/* ── Left: brand panel ─────────────────────────────── */}
      <div
        className="hidden md:flex"
        style={{
          flex: "1 1 0",
          position: "relative",
          overflow: "hidden",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "3rem 3.5rem",
          borderRight: "1px solid var(--border)",
          background: "var(--bg)",
        }}
      >
        {/* Grain */}
        <div className="grain-overlay" style={{ opacity: 0.045 }} />

        {/* Gold glow */}
        <div
          style={{
            position: "absolute",
            bottom: "-80px",
            left: "-80px",
            width: "480px",
            height: "480px",
            borderRadius: "50%",
            background:
              "radial-gradient(circle, rgba(181,159,74,0.09) 0%, transparent 65%)",
            pointerEvents: "none",
          }}
        />

        {/* Top: wordmark */}
        <div style={{ position: "relative", zIndex: 1, display: "flex", alignItems: "center", gap: "0.625rem" }}>
          <img src="/logo.png" alt="Garvis" style={{ width: "32px", height: "32px", display: "block" }} />
          <span
            style={{
              fontFamily: "'Instrument Serif', serif",
              fontSize: "1.5rem",
              fontWeight: 400,
              color: "var(--text)",
              letterSpacing: "0.01em",
            }}
          >
            Garvis
          </span>
        </div>

        {/* Middle: hero quote */}
        <div style={{ position: "relative", zIndex: 1 }}>
          <blockquote
            style={{
              fontFamily: "'Instrument Serif', serif",
              fontSize: "clamp(1.6rem, 2.8vw, 2.4rem)",
              fontStyle: "italic",
              fontWeight: 400,
              color: "var(--text)",
              lineHeight: 1.2,
              letterSpacing: "-0.01em",
              margin: "0 0 3rem",
              maxWidth: "440px",
            }}
          >
            "Like having a brilliant friend who knows everything — and actually listens."
          </blockquote>

          {/* Feature list */}
          <ul
            style={{
              listStyle: "none",
              padding: 0,
              margin: 0,
              display: "flex",
              flexDirection: "column",
              gap: "1rem",
            }}
          >
            {[
              "Voice-first — just speak naturally",
              "Real-time web search & document QA",
              "Remembers you across every session",
            ].map((f) => (
              <li
                key={f}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.875rem",
                }}
              >
                <span
                  style={{
                    display: "inline-block",
                    width: "5px",
                    height: "5px",
                    borderRadius: "50%",
                    background: "var(--gold)",
                    flexShrink: 0,
                  }}
                />
                <span
                  style={{
                    fontFamily: "'Inter', sans-serif",
                    fontSize: "0.875rem",
                    color: "var(--text2)",
                    lineHeight: 1.4,
                  }}
                >
                  {f}
                </span>
              </li>
            ))}
          </ul>
        </div>

        {/* Bottom: waveform + label */}
        <div style={{ position: "relative", zIndex: 1 }}>
          <div className="waveform-bars" style={{ marginBottom: "1rem" }}>
            {[...Array(7)].map((_, i) => (
              <div key={i} className="waveform-bar" />
            ))}
          </div>
          <span className="label" style={{ color: "var(--text3)", letterSpacing: "0.18em" }}>
            VOICE · AI · LEARNING COMPANION
          </span>
        </div>
      </div>

      {/* ── Right: auth form ──────────────────────────────── */}
      <div
        style={{
          width: "100%",
          maxWidth: "460px",
          flexShrink: 0,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: "3rem 3.5rem",
          position: "relative",
        }}
      >
        {/* Back to home */}
        <a
          href="/"
          style={{
            position: "absolute",
            top: "1.75rem",
            left: "3.5rem",
            fontFamily: "'Space Mono', monospace",
            fontSize: "0.6rem",
            letterSpacing: "0.12em",
            textTransform: "uppercase",
            color: "var(--text3)",
            textDecoration: "none",
            transition: "color 0.15s",
          }}
          onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text2)")}
          onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text3)")}
        >
          ← Back
        </a>

        {/* Heading */}
        <div style={{ marginBottom: "2.5rem" }}>
          <h1
            style={{
              fontFamily: "'Instrument Serif', serif",
              fontSize: "2rem",
              fontWeight: 400,
              color: "var(--text)",
              margin: "0 0 0.5rem",
              letterSpacing: "-0.01em",
            }}
          >
            {isSignUp ? "Create account" : "Welcome back"}
          </h1>
          <p
            style={{
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.6rem",
              letterSpacing: "0.14em",
              textTransform: "uppercase",
              color: "var(--gold-dim)",
              margin: 0,
            }}
          >
            {isSignUp ? "Start for free, no card required" : "Sign in to your account"}
          </p>
        </div>

        {/* Google */}
        <button
          onClick={handleGoogle}
          disabled={loading}
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "0.75rem",
            width: "100%",
            padding: "0.75rem 1rem",
            background: "var(--surface)",
            border: "1px solid var(--border2)",
            borderRadius: "var(--radius)",
            fontFamily: "'Inter', sans-serif",
            fontSize: "0.875rem",
            color: "var(--text)",
            cursor: loading ? "not-allowed" : "pointer",
            opacity: loading ? 0.5 : 1,
            transition: "border-color 0.15s, background 0.15s",
            marginBottom: "1.5rem",
          }}
          onMouseEnter={(e) => {
            if (!loading) (e.currentTarget as HTMLElement).style.borderColor = "var(--border)";
          }}
          onMouseLeave={(e) => {
            (e.currentTarget as HTMLElement).style.borderColor = "var(--border2)";
          }}
        >
          <GoogleIcon />
          Continue with Google
        </button>

        {/* Divider */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "1rem",
            marginBottom: "1.5rem",
          }}
        >
          <div style={{ flex: 1, height: "1px", background: "var(--border)" }} />
          <span
            style={{
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.55rem",
              letterSpacing: "0.12em",
              color: "var(--text3)",
            }}
          >
            OR
          </span>
          <div style={{ flex: 1, height: "1px", background: "var(--border)" }} />
        </div>

        {/* Email form */}
        <form
          onSubmit={handleEmail}
          style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}
        >
          <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
            <label
              htmlFor="email"
              className="label"
              style={{ color: "var(--text3)", marginBottom: "0.375rem" }}
            >
              Email
            </label>
            <input
              id="email"
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="input-field"
            />
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
            <label
              htmlFor="password"
              className="label"
              style={{ color: "var(--text3)", marginBottom: "0.375rem" }}
            >
              Password
            </label>
            <input
              id="password"
              type="password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="input-field"
            />
          </div>

          {error && (
            <p
              style={{
                fontFamily: "'Space Mono', monospace",
                fontSize: "0.6rem",
                color: "#e55",
                letterSpacing: "0.04em",
                margin: 0,
              }}
            >
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="btn-primary"
            style={{ marginTop: "0.5rem", padding: "0.75rem", fontSize: "0.72rem" }}
          >
            {loading ? "Please wait…" : isSignUp ? "Create account" : "Sign in"}
          </button>
        </form>

        {/* Toggle */}
        <p
          style={{
            marginTop: "1.75rem",
            fontFamily: "'Inter', sans-serif",
            fontSize: "0.82rem",
            color: "var(--text3)",
            textAlign: "center",
          }}
        >
          {isSignUp ? "Already have an account? " : "Don't have an account? "}
          <button
            onClick={() => { setIsSignUp(!isSignUp); setError(""); }}
            style={{
              background: "none",
              border: "none",
              padding: 0,
              fontFamily: "inherit",
              fontSize: "inherit",
              color: "var(--gold)",
              cursor: "pointer",
              textDecoration: "underline",
              textUnderlineOffset: "3px",
            }}
          >
            {isSignUp ? "Sign in" : "Sign up free"}
          </button>
        </p>

        {/* Guest */}
        <p style={{ marginTop: "0.75rem", textAlign: "center" }}>
          <button
            onClick={() => router.push("/chat")}
            style={{
              background: "none",
              border: "none",
              padding: 0,
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.58rem",
              letterSpacing: "0.1em",
              textTransform: "uppercase",
              color: "var(--text3)",
              cursor: "pointer",
              transition: "color 0.15s",
            }}
            onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text2)")}
            onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text3)")}
          >
            Continue as guest →
          </button>
        </p>

        {/* Legal links */}
        <p style={{ marginTop: "2rem", textAlign: "center", display: "flex", justifyContent: "center", gap: "1rem" }}>
          <a
            href="/privacy"
            style={{
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.55rem",
              letterSpacing: "0.1em",
              textTransform: "uppercase",
              color: "var(--text3)",
              textDecoration: "none",
              transition: "color 0.15s",
            }}
            onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text2)")}
            onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text3)")}
          >
            Privacy Policy
          </a>
          <a
            href="/terms"
            style={{
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.55rem",
              letterSpacing: "0.1em",
              textTransform: "uppercase",
              color: "var(--text3)",
              textDecoration: "none",
              transition: "color 0.15s",
            }}
            onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text2)")}
            onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.color = "var(--text3)")}
          >
            Terms of Service
          </a>
        </p>
      </div>
    </div>
  );
}

function GoogleIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 18 18" xmlns="http://www.w3.org/2000/svg">
      <path d="M17.64 9.2c0-.637-.057-1.251-.164-1.84H9v3.481h4.844c-.209 1.125-.843 2.078-1.796 2.717v2.258h2.908c1.702-1.567 2.684-3.875 2.684-6.615z" fill="#4285F4"/>
      <path d="M9 18c2.43 0 4.467-.806 5.956-2.184l-2.908-2.258c-.806.54-1.837.86-3.048.86-2.344 0-4.328-1.584-5.036-3.711H.957v2.332A8.997 8.997 0 0 0 9 18z" fill="#34A853"/>
      <path d="M3.964 10.707A5.41 5.41 0 0 1 3.682 9c0-.593.102-1.17.282-1.707V4.961H.957A8.996 8.996 0 0 0 0 9c0 1.452.348 2.827.957 4.039l3.007-2.332z" fill="#FBBC05"/>
      <path d="M9 3.58c1.321 0 2.508.454 3.44 1.345l2.582-2.58C13.463.891 11.426 0 9 0A8.997 8.997 0 0 0 .957 4.961L3.964 7.293C4.672 5.163 6.656 3.58 9 3.58z" fill="#EA4335"/>
    </svg>
  );
}
