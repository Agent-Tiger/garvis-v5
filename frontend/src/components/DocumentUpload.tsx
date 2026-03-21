"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import type { Document } from "@/types";

type UploadState = "idle" | "uploading" | "processing" | "done" | "error";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

function getUserId(): string {
  if (typeof window === "undefined") return "anonymous";
  const key = "garvis_user_id";
  let id = localStorage.getItem(key);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(key, id);
  }
  return id;
}

const ACCEPTED_TYPES = [
  "application/pdf",
  "text/plain",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
];
const ACCEPTED_EXTENSIONS = ".pdf,.txt,.docx";

export function DocumentUpload() {
  const [uploadState,  setUploadState]  = useState<UploadState>("idle");
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [isDragOver,   setIsDragOver]   = useState(false);
  const [documents,    setDocuments]    = useState<Document[]>([]);
  const [loadingDocs,  setLoadingDocs]  = useState(true);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Load existing documents on mount
  useEffect(() => {
    let cancelled = false;
    async function fetchDocuments() {
      try {
        const response = await fetch(`${BACKEND_URL}/api/documents/list`, {
          headers: { "x-user-id": getUserId() },
        });
        if (!response.ok) return;
        const data = (await response.json()) as { documents: Array<{ doc_id: string; filename: string; chunks: number }> };
        if (!cancelled) {
          setDocuments(
            data.documents.map((d) => ({
              doc_id: d.doc_id,
              filename: d.filename,
              chunks: d.chunks,
              uploaded_at: new Date(),
            }))
          );
        }
      } catch {
        // Fail silently — start with empty list
      } finally {
        if (!cancelled) setLoadingDocs(false);
      }
    }
    fetchDocuments();
    return () => { cancelled = true; };
  }, []);

  const uploadFile = useCallback(async (file: File) => {
    if (!ACCEPTED_TYPES.includes(file.type)) {
      setErrorMessage("Only PDF, TXT, and DOCX files are accepted.");
      setUploadState("error");
      return;
    }
    setUploadState("uploading");
    setErrorMessage("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const response = await fetch(`${BACKEND_URL}/api/documents/upload`, {
        method: "POST",
        headers: { "x-user-id": getUserId() },
        body: formData,
      });
      if (!response.ok) {
        const text = await response.text();
        throw new Error(text || `Upload failed with status ${response.status}`);
      }
      setUploadState("processing");
      const data = (await response.json()) as { doc_id: string; filename: string; chunks: number };
      setDocuments((prev) => [{ doc_id: data.doc_id, filename: data.filename, chunks: data.chunks, uploaded_at: new Date() }, ...prev]);
      setUploadState("done");
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "An unknown error occurred.");
      setUploadState("error");
    }
  }, []);

  const handleFileSelect = useCallback((files: FileList | null) => {
    if (!files || files.length === 0) return;
    uploadFile(files[0]);
  }, [uploadFile]);

  const handleDrop = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragOver(false);
    handleFileSelect(e.dataTransfer.files);
  }, [handleFileSelect]);

  const isLoading = uploadState === "uploading" || uploadState === "processing";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>

      {/* ── Drop zone ── */}
      <div
        role="button"
        tabIndex={0}
        aria-label="Upload document — click or drag and drop"
        onClick={() => fileInputRef.current?.click()}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") fileInputRef.current?.click(); }}
        onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
        onDragLeave={() => setIsDragOver(false)}
        onDrop={handleDrop}
        style={{
          border: `1px dashed ${isDragOver ? "var(--gold-dim)" : "var(--border2)"}`,
          borderRadius: "var(--radius)",
          padding: "2.5rem 2rem",
          textAlign: "center",
          cursor: isLoading ? "not-allowed" : "pointer",
          background: isDragOver ? "rgba(181,159,74,0.03)" : "var(--surface)",
          opacity: isLoading ? 0.6 : 1,
          pointerEvents: isLoading ? "none" : "auto",
          transition: "border-color 0.15s, background 0.15s",
        }}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept={ACCEPTED_EXTENSIONS}
          style={{ display: "none" }}
          onChange={(e) => { handleFileSelect(e.target.files); e.target.value = ""; }}
          disabled={isLoading}
          aria-hidden="true"
        />

        {/* Upload icon */}
        <div style={{ display: "flex", justifyContent: "center", marginBottom: "1rem" }}>
          <svg width="36" height="36" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <path d="M20 28V16M20 16L15 21M20 16L25 21" stroke="var(--gold-dim)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M10 30C6.686 30 4 27.314 4 24C4 21.076 5.952 18.606 8.656 17.82C8.558 17.388 8.5 16.94 8.5 16.5C8.5 12.358 11.858 9 16 9C18.024 9 19.862 9.828 21.2 11.162C21.928 10.428 22.914 10 24 10C26.21 10 28 11.79 28 14C28 14.214 27.98 14.424 27.946 14.628C30.236 15.566 32 17.77 32 20.5C32 24.09 29.09 27 25.5 27H25" stroke="var(--gold-dim)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>

        {uploadState === "uploading" ? (
          <>
            <p style={{ fontFamily: "'Inter', sans-serif", fontSize: "0.875rem", color: "var(--text)", margin: "0 0 0.25rem" }}>Uploading…</p>
            <p style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.6rem", letterSpacing: "0.1em", color: "var(--text3)", margin: 0 }}>Sending file to server</p>
          </>
        ) : uploadState === "processing" ? (
          <>
            <p style={{ fontFamily: "'Inter', sans-serif", fontSize: "0.875rem", color: "var(--text)", margin: "0 0 0.25rem" }}>Processing…</p>
            <p style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.6rem", letterSpacing: "0.1em", color: "var(--text3)", margin: 0 }}>Extracting and indexing content</p>
          </>
        ) : (
          <>
            <p style={{ fontFamily: "'Inter', sans-serif", fontSize: "0.875rem", color: "var(--text)", margin: "0 0 0.25rem" }}>Drop a file here, or click to browse</p>
            <p style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.6rem", letterSpacing: "0.1em", color: "var(--text3)", margin: 0 }}>PDF · TXT · DOCX</p>
          </>
        )}
      </div>

      {/* ── Status messages ── */}
      {uploadState === "done" && (
        <p style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontFamily: "'Space Mono', monospace", fontSize: "0.65rem", letterSpacing: "0.08em", color: "rgba(52,211,153,0.9)", margin: 0 }}>
          <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
            <path d="M3 8L6.5 11.5L13 5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          Document uploaded and indexed successfully.
        </p>
      )}

      {uploadState === "error" && (
        <p style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontFamily: "'Space Mono', monospace", fontSize: "0.65rem", letterSpacing: "0.08em", color: "#e55", margin: 0 }}>
          <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
            <path d="M8 5V8M8 11H8.01" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
            <circle cx="8" cy="8" r="6.5" stroke="currentColor" strokeWidth="1.5" />
          </svg>
          {errorMessage || "Upload failed. Please try again."}
        </p>
      )}

      {/* ── Document list ── */}
      {(loadingDocs || documents.length > 0) && (
        <div>
          <p
            style={{
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.58rem",
              letterSpacing: "0.18em",
              textTransform: "uppercase",
              color: "var(--gold-dim)",
              marginBottom: "0.75rem",
            }}
          >
            Your documents
          </p>
          {loadingDocs && (
            <p style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.65rem", color: "var(--text3)", margin: 0 }}>
              Loading…
            </p>
          )}
          <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {documents.map((doc) => (
              <li
                key={doc.doc_id}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.75rem",
                  padding: "0.75rem 1rem",
                  background: "var(--surface)",
                  border: "1px solid var(--border)",
                  borderRadius: "var(--radius)",
                }}
              >
                {/* Document icon */}
                <svg width="16" height="16" viewBox="0 0 18 18" fill="none" aria-hidden="true" style={{ flexShrink: 0 }}>
                  <path d="M4 2H11L15 6V16C15 16.552 14.552 17 14 17H4C3.448 17 3 16.552 3 16V3C3 2.448 3.448 2 4 2Z" stroke="var(--gold-dim)" strokeWidth="1.4" strokeLinejoin="round" />
                  <path d="M11 2V6H15" stroke="var(--gold-dim)" strokeWidth="1.4" strokeLinejoin="round" />
                </svg>
                <div style={{ minWidth: 0 }}>
                  <p style={{ fontFamily: "'Inter', sans-serif", fontSize: "0.85rem", color: "var(--text)", margin: "0 0 0.125rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {doc.filename}
                  </p>
                  <p style={{ fontFamily: "'Space Mono', monospace", fontSize: "0.58rem", letterSpacing: "0.06em", color: "var(--text3)", margin: 0 }}>
                    {doc.chunks} chunk{doc.chunks !== 1 ? "s" : ""} · {doc.uploaded_at.toLocaleDateString()}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
