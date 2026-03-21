"use client";

import { useInView } from "@/hooks/useInView";

const STATS = [
  { value: "< 3 SEC",  desc: "First audio response"  },
  { value: "VOICE",    desc: "Hands-free, always"     },
  { value: "MEMORY",   desc: "Learns you over time"   },
];

export default function StatsStrip() {
  const [ref, inView] = useInView<HTMLDivElement>({ threshold: 0.3 });

  return (
    <div
      style={{
        background: "var(--surface)",
        borderTop: "1px solid var(--border)",
        borderBottom: "1px solid var(--border)",
        padding: "3.5rem 2.5rem",
      }}
    >
      <div
        ref={ref}
        className="reveal-group stats-grid"
        style={{
          maxWidth: "900px",
          margin: "0 auto",
          display: "grid",
          gridTemplateColumns: "1fr 1fr 1fr",
          gap: 0,
        }}
      >
        {STATS.map((stat, i) => (
          <div
            key={stat.value}
            className={`reveal ${inView ? "in-view" : ""}`}
            style={{
              textAlign: "center",
              padding: "0 2.5rem",
              borderRight: i < STATS.length - 1 ? "1px solid var(--border)" : "none",
            }}
          >
            {/* Value */}
            <div
              style={{
                fontFamily: "'Space Mono', monospace",
                fontSize: "clamp(1.6rem, 3vw, 2.5rem)",
                color: "var(--gold)",
                letterSpacing: "-0.02em",
                lineHeight: 1,
              }}
            >
              {stat.value}
            </div>
            {/* Descriptor */}
            <div
              className="label"
              style={{ marginTop: "0.875rem", letterSpacing: "0.12em" }}
            >
              {stat.desc}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
