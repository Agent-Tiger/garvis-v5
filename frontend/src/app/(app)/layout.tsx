"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const handleSignOut = async () => {
    await supabase.auth.signOut();
    router.push("/login");
  };

  return (
    <div className="flex flex-col h-full">
      <nav className="flex items-center justify-end gap-3 px-4 py-3 border-b border-zinc-900 bg-zinc-950 shrink-0">
        <NavLink href="/chat" label="Chat" active={pathname === "/chat"}>
          <HomeIcon />
        </NavLink>
        <NavLink href="/documents" label="Documents" active={pathname === "/documents"}>
          <DocumentsIcon />
        </NavLink>
        <NavLink href="/settings" label="Settings" active={pathname === "/settings"}>
          <SettingsIcon />
        </NavLink>
        <button
          onClick={handleSignOut}
          aria-label="Sign out"
          className="transition-colors text-zinc-600 hover:text-zinc-400"
        >
          <SignOutIcon />
        </button>
      </nav>
      <div className="flex-1 min-h-0">{children}</div>
    </div>
  );
}

function NavLink({ href, label, active, children }: { href: string; label: string; active: boolean; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      aria-label={label}
      className={`transition-colors ${active ? "text-white" : "text-zinc-600 hover:text-zinc-400"}`}
    >
      {children}
    </Link>
  );
}

function HomeIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M3 8.5L10 2.5L17 8.5V17C17 17.552 16.552 18 16 18H13V13H7V18H4C3.448 18 3 17.552 3 17V8.5Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
    </svg>
  );
}

function DocumentsIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M5 3H12.5L16 6.5V17C16 17.552 15.552 18 15 18H5C4.448 18 4 17.552 4 17V4C4 3.448 4.448 3 5 3Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M12 3V7H16" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M7 11H13M7 14H11" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function SettingsIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="10" cy="10" r="2.5" stroke="currentColor" strokeWidth="1.5" />
      <path d="M10 2.5V4M10 16V17.5M17.5 10H16M4 10H2.5M15.303 4.697L14.243 5.757M5.757 14.243L4.697 15.303M15.303 15.303L14.243 14.243M5.757 5.757L4.697 4.697" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function SignOutIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M7 3H4C3.448 3 3 3.448 3 4V16C3 16.552 3.448 17 4 17H7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
      <path d="M13 7L17 10L13 13" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M17 10H7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
    </svg>
  );
}
