"use client";

export default function LoginPage() {
  return (
    <main className="flex h-full items-center justify-center bg-zinc-950">
      <div className="w-full max-w-sm space-y-6 p-8">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-white">Garvis</h1>
          <p className="mt-2 text-zinc-400">Sign in to continue</p>
        </div>
        <p className="text-center text-zinc-500 text-sm">
          Auth coming soon — for now, use the app directly.
        </p>
        <a
          href="/chat"
          className="block w-full rounded-lg bg-white px-4 py-3 text-center text-sm font-medium text-zinc-950 hover:bg-zinc-100 transition-colors"
        >
          Continue as guest
        </a>
      </div>
    </main>
  );
}
