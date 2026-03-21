"use client";

import type { Citation } from "@/types";

interface SourceDrawerProps {
  citations: Citation[];
  intent: string;
  isOpen: boolean;
  onClose: () => void;
}

export function SourceDrawer({
  citations,
  intent,
  isOpen,
  onClose,
}: SourceDrawerProps) {
  return (
    <>
      {/* Overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Drawer panel */}
      <div
        style={{
          position: "fixed",
          right: 0,
          top: 0,
          zIndex: 50,
          height: "100%",
          width: "360px",
          background: "var(--surface)",
          borderLeft: "1px solid var(--border)",
          display: "flex",
          flexDirection: "column",
          transform: isOpen ? "translateX(0)" : "translateX(100%)",
          transition: "transform 0.3s cubic-bezier(0.4,0,0.2,1)",
        }}
        role="dialog"
        aria-label="Sources"
        aria-modal="true"
      >
        {/* Header */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "1rem 1.25rem",
            borderBottom: "1px solid var(--border)",
            flexShrink: 0,
          }}
        >
          <span className="label-gold">Sources</span>
          <button
            onClick={onClose}
            className="label"
            style={{ background: "none", border: "none", cursor: "pointer", color: "var(--text3)" }}
            aria-label="Close"
          >
            ✕
          </button>
        </div>

        {/* Citation list */}
        <div className="flex-1 overflow-y-auto scrollbar-thin" style={{ padding: "1rem 1.25rem" }}>
          {citations.length === 0 ? (
            <p className="label" style={{ textAlign: "center", marginTop: "2rem" }}>No sources</p>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              {citations.map((citation, index) => (
                <li key={index}>
                  <div className="card" style={{ padding: "0.875rem" }}>
                    <p style={{ color: "var(--text)", fontSize: "0.8rem", fontWeight: 500, margin: "0 0 0.25rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {citation.title}
                    </p>
                    <p style={{ color: "var(--text2)", fontSize: "0.75rem", lineHeight: 1.5, margin: "0 0 0.5rem", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>
                      {citation.snippet}
                    </p>
                    <a
                      href={citation.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      style={{ color: "var(--gold-dim)", fontSize: "0.7rem", fontFamily: "'Space Mono', monospace", display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", textDecoration: "none" }}
                    >
                      {citation.url}
                    </a>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
