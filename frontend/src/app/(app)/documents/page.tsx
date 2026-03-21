"use client";

import { DocumentUpload } from "@/components/DocumentUpload";

export default function DocumentsPage() {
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
          Documents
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
          Upload files for Garvis to reference in conversation
        </p>
      </div>

      <DocumentUpload />
    </main>
  );
}
