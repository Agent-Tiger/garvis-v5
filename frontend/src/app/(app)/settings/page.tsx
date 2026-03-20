"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/hooks/useAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";
const PRO_PRICE_ID = process.env.NEXT_PUBLIC_STRIPE_PRO_PRICE_ID ?? "";

interface UsageData {
  plan: string;
  voice_seconds_used: number;
  voice_seconds_limit: number;
  doc_count: number;
  doc_limit: number;
  reset_at?: string;
}

export default function SettingsPage() {
  const { user } = useAuth();
  const [upgrading, setUpgrading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [usage, setUsage] = useState<UsageData | null>(null);
  const [usageLoading, setUsageLoading] = useState(true);

  useEffect(() => {
    async function fetchUsage() {
      try {
        const userId = user?.id ?? (localStorage.getItem("garvis_user_id") ?? "anonymous");
        const res = await fetch(`${BACKEND_URL}/api/billing/usage`, {
          headers: { "x-user-id": userId },
        });
        if (res.ok) {
          setUsage(await res.json());
        }
      } catch {
        // Ignore — usage display is optional
      } finally {
        setUsageLoading(false);
      }
    }
    fetchUsage();
  }, [user?.id]);

  async function handleUpgrade() {
    if (!PRO_PRICE_ID) {
      setError("Billing not configured — set NEXT_PUBLIC_STRIPE_PRO_PRICE_ID.");
      return;
    }
    setUpgrading(true);
    setError(null);
    try {
      const res = await fetch(`${BACKEND_URL}/api/billing/checkout`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          price_id: PRO_PRICE_ID,
          success_url: `${window.location.origin}/settings?upgraded=1`,
          cancel_url: `${window.location.origin}/settings`,
        }),
      });
      if (!res.ok) throw new Error(`${res.status}`);
      const { url } = await res.json();
      window.location.href = url;
    } catch (err) {
      setError("Could not start checkout. Please try again.");
      setUpgrading(false);
    }
  }

  return (
    <main className="min-h-full bg-zinc-950 p-8 max-w-2xl mx-auto">
      <h1 className="text-2xl font-semibold text-white mb-8">Settings</h1>
      <div className="space-y-4">
        <div className="rounded-xl bg-zinc-900 border border-zinc-800 p-6">
          <h2 className="text-sm font-medium text-zinc-400 uppercase tracking-wider mb-4">
            Account
          </h2>
          <p className="text-sm text-zinc-400">{user?.email ?? "Guest (not signed in)"}</p>
          <p className="text-xs text-zinc-600 mt-1">
            {user ? "Signed in via Supabase" : <a href="/login" className="underline hover:text-zinc-400">Sign in</a>}
          </p>
        </div>

        <div className="rounded-xl bg-zinc-900 border border-zinc-800 p-6">
          <h2 className="text-sm font-medium text-zinc-400 uppercase tracking-wider mb-4">
            Plan
          </h2>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-white font-medium capitalize">
                {usage ? `${usage.plan} plan` : "Free tier"}
              </p>
              <p className="text-zinc-500 text-sm">
                {usage?.plan === "pro"
                  ? "300 voice minutes/month · 50 documents"
                  : "20 voice minutes/day · Web search"}
              </p>
            </div>
            {(!usage || usage.plan === "free") && (
              <button
                onClick={handleUpgrade}
                disabled={upgrading}
                className="rounded-lg bg-white px-4 py-2 text-sm font-medium text-zinc-950 hover:bg-zinc-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {upgrading ? "Redirecting…" : "Upgrade to Pro"}
              </button>
            )}
          </div>
          {error && (
            <p className="mt-3 text-sm text-red-400">{error}</p>
          )}

          {/* Usage stats */}
          {!usageLoading && usage && (
            <div className="mt-5 space-y-3">
              <div>
                <div className="flex justify-between text-xs text-zinc-400 mb-1">
                  <span>Voice used</span>
                  <span>
                    {Math.round(usage.voice_seconds_used / 60)} /{" "}
                    {Math.round(usage.voice_seconds_limit / 60)} min
                    {usage.plan === "free" ? " today" : " this month"}
                  </span>
                </div>
                <div className="h-1.5 rounded-full bg-zinc-800 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-white transition-all"
                    style={{
                      width: `${Math.min(
                        100,
                        (usage.voice_seconds_used / usage.voice_seconds_limit) * 100
                      )}%`,
                    }}
                  />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-xs text-zinc-400 mb-1">
                  <span>Documents</span>
                  <span>
                    {usage.doc_count} / {usage.doc_limit} uploaded
                  </span>
                </div>
                <div className="h-1.5 rounded-full bg-zinc-800 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-white transition-all"
                    style={{
                      width: `${Math.min(
                        100,
                        (usage.doc_count / usage.doc_limit) * 100
                      )}%`,
                    }}
                  />
                </div>
              </div>
              {usage.reset_at && (
                <p className="text-xs text-zinc-600">
                  Resets {new Date(usage.reset_at).toLocaleDateString()}
                </p>
              )}
            </div>
          )}

          <div className="mt-6 pt-6 border-t border-zinc-800 grid grid-cols-2 gap-4">
            <div className="rounded-lg bg-zinc-800 p-4">
              <p className="text-xs text-zinc-500 mb-1">Free</p>
              <p className="text-white font-semibold text-lg">$0</p>
              <ul className="mt-3 space-y-1 text-sm text-zinc-400">
                <li>20 min voice/day</li>
                <li>Web search</li>
              </ul>
            </div>
            <div className="rounded-lg bg-zinc-800 border border-zinc-600 p-4 relative">
              <span className="absolute -top-2.5 left-3 text-xs bg-white text-zinc-950 font-semibold px-2 py-0.5 rounded-full">
                Pro
              </span>
              <p className="text-xs text-zinc-500 mb-1">Pro</p>
              <p className="text-white font-semibold text-lg">$15<span className="text-sm font-normal text-zinc-400">/mo</span></p>
              <ul className="mt-3 space-y-1 text-sm text-zinc-400">
                <li>300 min voice/month</li>
                <li>50 document uploads</li>
                <li>Long-term memory</li>
                <li>Financial data</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
