"use client";

import { useState, useCallback, useRef } from "react";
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
  const [uploadState, setUploadState] = useState<UploadState>("idle");
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [isDragOver, setIsDragOver] = useState(false);
  const [documents, setDocuments] = useState<Document[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);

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

      const data = (await response.json()) as {
        doc_id: string;
        filename: string;
        chunks: number;
      };

      const newDoc: Document = {
        doc_id: data.doc_id,
        filename: data.filename,
        chunks: data.chunks,
        uploaded_at: new Date(),
      };

      setDocuments((prev) => [newDoc, ...prev]);
      setUploadState("done");
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "An unknown error occurred.";
      setErrorMessage(message);
      setUploadState("error");
    }
  }, []);

  const handleFileSelect = useCallback(
    (files: FileList | null) => {
      if (!files || files.length === 0) return;
      const file = files[0];
      uploadFile(file);
    },
    [uploadFile]
  );

  const handleDragOver = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragOver(true);
  }, []);

  const handleDragLeave = useCallback(() => {
    setIsDragOver(false);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setIsDragOver(false);
      handleFileSelect(e.dataTransfer.files);
    },
    [handleFileSelect]
  );

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      handleFileSelect(e.target.files);
      // Reset so same file can be re-selected
      e.target.value = "";
    },
    [handleFileSelect]
  );

  const handleZoneClick = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

  const isLoading = uploadState === "uploading" || uploadState === "processing";

  return (
    <div className="space-y-6">
      {/* Drop zone */}
      <div
        role="button"
        tabIndex={0}
        aria-label="Upload document — click or drag and drop"
        onClick={handleZoneClick}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") handleZoneClick();
        }}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors select-none ${
          isDragOver
            ? "border-zinc-500 bg-zinc-900"
            : "border-zinc-700 hover:border-zinc-600 hover:bg-zinc-900/50"
        } ${isLoading ? "pointer-events-none opacity-60" : ""}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept={ACCEPTED_EXTENSIONS}
          className="sr-only"
          onChange={handleInputChange}
          disabled={isLoading}
          aria-hidden="true"
        />

        {/* Upload icon */}
        <div className="flex justify-center mb-4">
          <svg
            width="40"
            height="40"
            viewBox="0 0 40 40"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            className="text-zinc-500"
            aria-hidden="true"
          >
            <path
              d="M20 28V16M20 16L15 21M20 16L25 21"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <path
              d="M10 30C6.686 30 4 27.314 4 24C4 21.076 5.952 18.606 8.656 17.82C8.558 17.388 8.5 16.94 8.5 16.5C8.5 12.358 11.858 9 16 9C18.024 9 19.862 9.828 21.2 11.162C21.928 10.428 22.914 10 24 10C26.21 10 28 11.79 28 14C28 14.214 27.98 14.424 27.946 14.628C30.236 15.566 32 17.77 32 20.5C32 24.09 29.09 27 25.5 27H25"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>

        {uploadState === "idle" || uploadState === "done" || uploadState === "error" ? (
          <>
            <p className="text-white text-sm font-medium mb-1">
              Drop a file here, or click to browse
            </p>
            <p className="text-zinc-500 text-xs">PDF, TXT, DOCX — one file at a time</p>
          </>
        ) : uploadState === "uploading" ? (
          <>
            <p className="text-white text-sm font-medium mb-1">Uploading...</p>
            <p className="text-zinc-500 text-xs">Sending file to server</p>
          </>
        ) : (
          <>
            <p className="text-white text-sm font-medium mb-1">Processing...</p>
            <p className="text-zinc-500 text-xs">Extracting and indexing content</p>
          </>
        )}
      </div>

      {/* Status messages */}
      {uploadState === "done" && (
        <p className="text-green-400 text-sm flex items-center gap-2">
          <svg
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
          >
            <path
              d="M3 8L6.5 11.5L13 5"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          Document uploaded and indexed successfully.
        </p>
      )}

      {uploadState === "error" && (
        <p className="text-red-400 text-sm flex items-center gap-2">
          <svg
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
          >
            <path
              d="M8 5V8M8 11H8.01"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
            />
            <circle cx="8" cy="8" r="6.5" stroke="currentColor" strokeWidth="1.5" />
          </svg>
          {errorMessage || "Upload failed. Please try again."}
        </p>
      )}

      {/* Document list */}
      {documents.length > 0 && (
        <div>
          <h2 className="text-sm font-medium text-zinc-400 uppercase tracking-wider mb-3">
            Uploaded Documents
          </h2>
          <ul className="space-y-2">
            {documents.map((doc) => (
              <li
                key={doc.doc_id}
                className="flex items-center justify-between rounded-lg bg-zinc-900 border border-zinc-800 px-4 py-3"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <svg
                    width="18"
                    height="18"
                    viewBox="0 0 18 18"
                    fill="none"
                    xmlns="http://www.w3.org/2000/svg"
                    className="text-zinc-500 shrink-0"
                    aria-hidden="true"
                  >
                    <path
                      d="M4 2H11L15 6V16C15 16.552 14.552 17 14 17H4C3.448 17 3 16.552 3 16V3C3 2.448 3.448 2 4 2Z"
                      stroke="currentColor"
                      strokeWidth="1.4"
                      strokeLinejoin="round"
                    />
                    <path
                      d="M11 2V6H15"
                      stroke="currentColor"
                      strokeWidth="1.4"
                      strokeLinejoin="round"
                    />
                  </svg>
                  <div className="min-w-0">
                    <p className="text-white text-sm font-medium truncate">
                      {doc.filename}
                    </p>
                    <p className="text-zinc-500 text-xs">
                      {doc.chunks} chunk{doc.chunks !== 1 ? "s" : ""} &middot;{" "}
                      {doc.uploaded_at.toLocaleDateString()}
                    </p>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
