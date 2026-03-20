"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_LINKS = [
  { href: "/chat", label: "Chat" },
  { href: "/documents", label: "Documents" },
  { href: "/settings", label: "Settings" },
];

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="flex flex-col h-full">
      <nav className="flex items-center gap-1 px-4 py-3 border-b border-zinc-800 bg-zinc-950 shrink-0">
        <span className="text-white font-semibold mr-4">Garvis</span>
        {NAV_LINKS.map(({ href, label }) => (
          <Link
            key={href}
            href={href}
            className={`px-3 py-1.5 rounded-md text-sm transition-colors ${
              pathname === href
                ? "bg-zinc-800 text-white"
                : "text-zinc-400 hover:text-white hover:bg-zinc-800/60"
            }`}
          >
            {label}
          </Link>
        ))}
      </nav>
      <div className="flex-1 min-h-0">{children}</div>
    </div>
  );
}
