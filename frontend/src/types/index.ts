export type PipelineState = "idle" | "listening" | "thinking" | "speaking";

export interface TranscriptEntry {
  id: string;
  role: "user" | "assistant";
  text: string;
  timestamp: Date;
}

export interface Citation {
  url: string;
  title: string;
  snippet: string;
}

export interface SourcesMessage {
  type: "sources";
  citations: Citation[];
  intent: string;
}

export interface Document {
  doc_id: string;
  filename: string;
  chunks: number;
  uploaded_at: Date;
}

