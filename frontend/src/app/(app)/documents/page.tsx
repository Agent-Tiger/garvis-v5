"use client";

import { DocumentUpload } from "@/components/DocumentUpload";

export default function DocumentsPage() {
  return (
    <main className="min-h-full bg-zinc-950 p-8 max-w-2xl mx-auto">
      <h1 className="text-2xl font-semibold text-white mb-8">Documents</h1>
      <DocumentUpload />
    </main>
  );
}
