# Patterns & Conventions

## User Identity

**Never use Supabase `user.id`** for backend data. Always use the localStorage UUID:

```ts
// Frontend — import from here, nowhere else
import { getUserId } from "@/lib/utils";
const userId = getUserId();  // crypto.randomUUID(), persisted as "garvis_user_id"
```

```python
# Backend — comes in as x-user-id header
x_user_id: str = Header(..., alias="x-user-id")
```

The Supabase auth user is only used for frontend session state (email display, auth guards). All data storage uses the localStorage UUID.

## ContextPayload — Tool Return Shape

Every tool must return `ContextPayload` from `app/tools/normalizer.py`:

```python
@dataclass
class ContextPayload:
    intent: str
    content: str                  # voice-ready text, no markdown
    citations: list[Citation] = field(default_factory=list)

    def is_empty(self) -> bool:   # True if no useful context retrieved
        return not self.content.strip()
```

`Citation` has `url`, `title`, `snippet`. Voice.py injects `content` into the Gemini prompt and sends `citations` to frontend as JSON.

## OAuthTokenManager

All 4 OAuth providers (Gmail, Calendar, Notion, Slack) use the shared manager:

```python
from app.services.oauth_token_manager import get_token_manager

token_mgr = get_token_manager(settings)  # singleton
token     = await token_mgr.get_valid_token(user_id, "gmail", client_id, client_secret, token_url)
await token_mgr.store_tokens(user_id, "gmail", access_token, refresh_token, expires_in)
await token_mgr.delete_tokens(user_id, "gmail")
await token_mgr.revoke_and_delete(user_id, "gmail", revoke_url)
row = await token_mgr.get_token_row(user_id, "gmail")  # or None
```

Tokens stored in Supabase `user_oauth_tokens` with `(user_id, provider)` unique constraint.

## CSRF State Signing

All OAuth routes use shared HMAC helpers from `app/services/oauth_helpers.py`:

```python
from app.services.oauth_helpers import sign_state, verify_state

state    = sign_state(user_id)          # → "user_id|sha256_hex"
user_id  = verify_state(state)          # raises HTTPException on tamper
```

All use the same `GMAIL_STATE_SECRET` key (confusingly named but intentional — one secret for all Google OAuth flows).

## Intent Classification → Tool Dispatch

```
classify_intent(transcript) → {
    "intent": "gmail_search",
    "entities": ["invoice", "Acme Corp"],       ← use these for Gmail queries
    "rephrased_queries": ["invoice from Acme Corp"],  ← use for web search only
    "gmail_filters": {"from": "...", "subject": "..."}
}
```

**Gmail queries use `entities` only, never `rephrased_queries`.** The entities are lowercase keywords; rephrased_queries are full sentences that confuse the Gmail API.

## SSE Event Schema

```ts
// Frontend parses these from the SSE stream
type VoiceEvent =
  | { type: "transcript"; text: string }
  | { type: "response"; text: string; citations: Citation[]; intent: string; function_turns: unknown[] }
  | { type: "audio_chunk"; data: string }   // base64 PCM, 22050Hz 16-bit mono
  | { type: "audio_done" }
  | { type: "done" }
  | { type: "ignored" }
  | { type: "error"; message: string }
```

## Gemini History Format

Short-term history (for Gemini continuity) is stored in `historyRef.current` as:
```ts
{ role: "user" | "model", parts: [{ text: "..." }] }[]
```

Redis stores it differently: `[{role, content}]` pairs. The `GET /api/session/history` endpoint converts Redis format back to Gemini format.

## Frontend OAuth Hook

```ts
import { useOAuthProvider } from "@/hooks/useOAuthProvider";

const { connected, loading, error, connect, disconnect } = useOAuthProvider("gmail");
// provider: "gmail" | "calendar" | "notion" | "slack"
```

The hook calls `/api/${provider}/status` on mount and handles connect/disconnect flows.

## useVoiceSession Ref Pattern

Critical state that must be current inside async callbacks is stored in refs alongside state:

```ts
const pipelineStateRef = useRef<PipelineState>("idle");
// Always update both:
setPipelineState("listening");
pipelineStateRef.current = "listening";
```

This prevents stale closure bugs in the MediaRecorder `onstop` and SSE event handlers.

## Document Embedding

OpenAI `text-embedding-3-small` (1536 dims) used for both document chunks and query embeddings. The Qdrant collection is `garvis_documents`, filtered by `user_id` payload field. The same OpenAI key powers long-term memory embeddings in `user_memories`.
