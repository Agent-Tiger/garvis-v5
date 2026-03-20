"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function CallbackPage() {
  const router = useRouter();
  useEffect(() => {
    router.push("/chat");
  }, [router]);
  return (
    <div className="h-full bg-zinc-950 flex items-center justify-center">
      <p className="text-zinc-400">Redirecting...</p>
    </div>
  );
}
