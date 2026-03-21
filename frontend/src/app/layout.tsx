import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Garvis — Voice AI",
  description:
    "Garvis is a voice-first AI companion. Ask questions, explore ideas, and learn — all through natural conversation.",
  icons: { icon: "/favicon.ico" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="h-full">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#050505" />
      </head>
      <body className="h-full antialiased" style={{ background: "var(--bg)", color: "var(--text)" }}>
        {children}
      </body>
    </html>
  );
}
