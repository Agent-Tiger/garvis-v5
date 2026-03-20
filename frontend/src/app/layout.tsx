import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Garvis — Voice AI Learning Companion",
  description:
    "Garvis is a voice-first AI learning companion. Ask questions, explore ideas, and learn — all through natural conversation.",
  icons: {
    icon: "/favicon.ico",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="h-full">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#09090b" />
      </head>
      <body className="h-full bg-zinc-950 text-zinc-100 antialiased">
        {children}
      </body>
    </html>
  );
}
