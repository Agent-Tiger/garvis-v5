# Garvis — Frontend Reference

Next.js 15.1, React 19, TypeScript 5.7, Tailwind CSS 3.4. All dark theme (zinc-950 base).

## Run

```bash
cd frontend
npm install   # first time
npm run dev   # http://localhost:3000
```

---

## Route Structure

```
app/
├── page.tsx                    # Root — auth redirect (→ /chat or /login)
├── layout.tsx                  # Root layout (dark theme, metadata)
├── auth/
│   └── callback/
│       └── page.tsx            # OAuth callback — exchanges token, redirects to /chat
├── (auth)/
│   └── login/
│       └── page.tsx            # Login — Google OAuth + email/password
└── (app)/                      # Authenticated section (shared nav)
    ├── layout.tsx              # App layout — nav bar (Chat, Documents, Settings, Sign out)
    ├── chat/
    │   └── page.tsx            # Voice chat — renders <VoiceInterface />
    ├── documents/
    │   └── page.tsx            # Document manager — renders <DocumentUpload />
    └── settings/
        └── page.tsx            # Usage stats + billing — fetches /api/billing/usage
```

**Route groups:** `(auth)` and `(app)` are Next.js route groups — parentheses are stripped from URLs.

**Critical:** OAuth redirects to `/auth/callback` (real directory), not `/(auth)/callback`.

---

## Pages

### Root (`app/page.tsx`)
Checks Supabase session on mount → redirects to `/chat` (authenticated) or `/login` (not authenticated).

### Login (`app/(auth)/login/page.tsx`)
- Google OAuth button → `signInWithGoogle()` → Supabase OAuth flow
- Email/password form with sign-up toggle
- "Continue as guest" link → `/chat`
- Uses `useAuth` hook

### Auth Callback (`app/auth/callback/page.tsx`)
- Calls `supabase.auth.getSession()` to finalize OAuth token exchange
- Redirects to `/chat`

### Chat (`app/(app)/chat/page.tsx`)
Renders `<VoiceInterface />` full-screen.

### Documents (`app/(app)/documents/page.tsx`)
Renders `<DocumentUpload />`.

### Settings (`app/(app)/settings/page.tsx`)
- Fetches `GET /api/billing/usage` with `x-user-id` header
- Shows: plan badge, voice minutes progress bar, doc count progress bar, reset date
- "Upgrade to Pro" button (hidden for pro users) → Stripe checkout

### App Layout (`app/(app)/layout.tsx`)
Nav bar with icons: Chat (home), Documents, Settings, Sign out. Active state = white, inactive = zinc-600.

---

## Components

### `VoiceInterface` (`components/voice/VoiceInterface.tsx`)

Main voice chat UI. Uses `useVoiceSession`.

**Layout:**
1. **Top section:** Garvis logo + `<WaveformVisualizer>` + `<StatusIndicator>`
2. **Middle:** `<TranscriptPanel>`
3. **Bottom:** `<VoiceButton>`
4. **Floating:** Sources button (shown only when `citations.length > 0`) → opens `<SourceDrawer>`

Active analyser: mic analyser while listening, TTS analyser (null in HTTP mode) while speaking.

### `VoiceButton` (`components/voice/VoiceButton.tsx`)

Record/stop/interrupt button.

- **Idle:** Blue mic icon — starts recording on click or spacebar
- **Listening:** Red, animated pulse ring — stops recording on click or spacebar
- **Speaking:** Gray — interrupts playback on click

Spacebar handler uses `preventDefault` to avoid page scroll.

### `StatusIndicator` (`components/voice/StatusIndicator.tsx`)

| State | Display |
|-------|---------|
| `idle` | "Hold SPACE to speak" |
| `listening` | Pulsing red dot + "Listening..." |
| `thinking` | "Thinking" + animated dot trail |
| `speaking` | "Speaking" |

### `WaveformVisualizer` (`components/voice/WaveformVisualizer.tsx`)

200×60px canvas. Reads time-domain data from `AnalyserNode` via RAF loop. Draws flat line when `active=false`. Uses `useWaveform` hook internally.

### `TranscriptPanel` (`components/TranscriptPanel.tsx`)

Scrollable conversation history. Auto-scrolls to latest message on update.

- User messages: right-aligned, zinc-700 background
- Assistant messages: left-aligned, zinc-800 background
- Timestamps shown on each bubble
- Empty state: "Your conversation will appear here"

### `SourceDrawer` (`components/SourceDrawer.tsx`)

Slide-in panel from right. Shows citations with title, snippet, and URL link. Semi-transparent overlay backdrop. Close button + overlay click to dismiss.

### `DocumentUpload` (`components/DocumentUpload.tsx`)

- Drag-and-drop zone + hidden file input (click zone triggers)
- Accepted: PDF, TXT, DOCX
- Upload states: idle → uploading → processing → done / error
- POSTs to `/api/documents/upload` with `x-user-id` header
- Shows doc list with filename, chunk count, upload date

---

## Hooks

### `useVoiceSession` (`hooks/useVoiceSession.ts`)

All voice logic. Returns:

```typescript
{
  pipelineState: PipelineState,   // "idle" | "listening" | "thinking" | "speaking"
  transcript: TranscriptEntry[],
  isRecording: boolean,
  startRecording: () => Promise<void>,
  stopRecording: () => void,
  interrupt: () => void,
  micAnalyserNode: AnalyserNode | null,
  ttsAnalyserNode: null,           // always null in HTTP mode
  citations: Citation[],
}
```

**Key internals:**
- `historyRef` — Gemini-format history array (`{role, parts}[]`), last 10 turns sent per request
- `getUserId()` — reads Supabase session user.id, falls back to localStorage UUID
- `playAudio(b64)` — decode base64 → Blob → `URL.createObjectURL` → `new Audio().play()`
- `currentAudio.current` — reference to playing `HTMLAudioElement` (for interrupt)

**SSE stream parsing:**
```typescript
// Reads line-by-line, looks for "data: {...}" lines
// Events: transcript → response → audio → done
```

### `useAuth` (`hooks/useAuth.ts`)

```typescript
{
  user: User | null,
  session: Session | null,
  loading: boolean,
  signInWithGoogle: () => Promise<...>,
  signInWithEmail: (email, password) => Promise<...>,
  signUpWithEmail: (email, password) => Promise<...>,
  signOut: () => Promise<...>,
}
```

Uses `supabase.auth.onAuthStateChange` for reactive updates. Google OAuth redirects to `${window.location.origin}/auth/callback`.

### `useWaveform` (`hooks/useWaveform.ts`)

RAF-based canvas drawing. `drawFrame()` reads AnalyserNode time-domain data → draws polyline. Stops RAF and draws flat line when inactive.

---

## Lib

### `lib/supabase.ts`

Singleton Supabase JS client. Reads `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`.

```typescript
export const supabase = createClient(supabaseUrl, supabaseAnon);
```

---

## Types (`types/index.ts`)

```typescript
type PipelineState = "idle" | "listening" | "thinking" | "speaking";

interface TranscriptEntry {
  id: string;        // crypto.randomUUID()
  role: "user" | "assistant";
  text: string;
  timestamp: Date;
}

interface Citation {
  url: string;
  title: string;
  snippet: string;
}

interface Document {
  doc_id: string;
  filename: string;
  chunks: number;
  uploaded_at: string;
}
```

---

## Environment Variables

See `docs/api-keys.md`. Template: `frontend/.env.local.example`.

Required for auth to work:
```
NEXT_PUBLIC_SUPABASE_URL=https://xxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
```
