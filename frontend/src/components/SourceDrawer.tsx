"use client";

import type { Citation } from "@/types";

interface SourceDrawerProps {
  citations: Citation[];
  intent: string;
  isOpen: boolean;
  onClose: () => void;
}

export function SourceDrawer({
  citations,
  intent,
  isOpen,
  onClose,
}: SourceDrawerProps) {
  return (
    <>
      {/* Overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Drawer panel */}
      <div
        className={`fixed right-0 top-0 z-50 h-full w-[380px] bg-zinc-900 border-l border-zinc-800 flex flex-col transition-transform duration-300 ease-in-out ${
          isOpen ? "translate-x-0" : "translate-x-full"
        }`}
        role="dialog"
        aria-label="Sources"
        aria-modal="true"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-zinc-800 shrink-0">
          <div>
            <h2 className="text-base font-semibold text-white">Sources</h2>
            {intent && (
              <p className="text-xs text-zinc-500 mt-0.5 truncate max-w-[280px]">
                {intent}
              </p>
            )}
          </div>
          <button
            onClick={onClose}
            className="text-zinc-400 hover:text-white transition-colors p-1 rounded-md hover:bg-zinc-800"
            aria-label="Close sources panel"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 18 18"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
              aria-hidden="true"
            >
              <path
                d="M4 4L14 14M14 4L4 14"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
              />
            </svg>
          </button>
        </div>

        {/* Citation list */}
        <div className="flex-1 overflow-y-auto px-4 py-4">
          {citations.length === 0 ? (
            <p className="text-zinc-500 text-sm text-center mt-8">
              No sources used
            </p>
          ) : (
            <ul className="space-y-2">
              {citations.map((citation, index) => (
                <li key={index}>
                  <div className="bg-zinc-800 rounded-lg p-3">
                    <p className="text-white text-sm font-medium truncate mb-1">
                      {citation.title}
                    </p>
                    <p className="text-zinc-400 text-xs line-clamp-2 mb-2">
                      {citation.snippet}
                    </p>
                    <a
                      href={citation.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-zinc-500 text-xs hover:text-zinc-300 transition-colors truncate block"
                    >
                      {citation.url}
                    </a>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
