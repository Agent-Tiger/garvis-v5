# Gotchas

Things that look fine but aren't, or that burned us before.

## Windows: `%-I` strftime format crashes

`calendar.py` uses `f"{start_dt.strftime('%-I%p').lower()}"` for 12-hour time without leading zero. `%-I` is Linux/macOS only. On Windows this raises `ValueError: Invalid format string`. This is currently in the codebase and will crash on Windows if a calendar event is read. Fix: use `%I` and strip leading zero manually with `.lstrip("0")`.

## Gmail: entities only, never rephrased_queries

The intent classifier returns both `entities: ["invoice", "Acme"]` and `rephrased_queries: ["invoices from Acme Corp"]`. For Gmail search, **only use `entities`**. Passing the full rephrased query to the Gmail API returns zero results because Gmail search uses keywords, not natural language phrases.

```python
# registry.py — correct pattern
query_parts = [e for e in entities if e.lower() not in _GMAIL_NOISE]
```

## Gmail: HTML-only emails need plain text extraction

Some Gmail messages have no `text/plain` MIME part. The Gmail tool must extract from `text/html` by stripping tags. If you skip this, the content field is empty and Garvis says "I couldn't find anything".

## Gemini: extract_memories needs ≥4 turns

`memory/extractor.py` bails out if history has fewer than 4 turns (`len(history) < 4`). This is intentional — extracting facts from 1-2 turns produces hallucinations.

## Supabase: service_role key required on backend

The `SUPABASE_KEY` env var must be the `service_role` key on the backend. The anon key triggers RLS 401 errors on all server-side writes to `user_memories`, `user_oauth_tokens`, and `user_plans`. The anon key is only correct for the frontend Supabase client.

## OAuth: GMAIL_STATE_SECRET used for all providers

The HMAC signing key for CSRF state is named `GMAIL_STATE_SECRET` but all 4 OAuth providers (Gmail, Calendar, Notion, Slack) use it. This is intentional — one secret, shared across all OAuth flows. Don't create separate secrets.

## Gemini function calling only in voice_stream

The `/api/voice` (non-streaming) endpoint does NOT support function calling. Gmail/Calendar/Notion intents silently fall back to a plain prompt response. Only `/api/voice/stream` has the two-pass Gemini + function execution loop.

## entity ordering in gmail_confirm_send

`registry.py` extracts email send params from the entities list positionally: `entities[0]` = to, `entities[1]` = subject. If the intent classifier returns entities in a different order (e.g., subject first), the send will fail silently or send to the wrong address. This relies on the classifier's consistency.

## BRK.B / BRK.A ticker support

The ticker regex was `^[A-Z]{1,5}$` which rejected `BRK.B` and `BRK.A`. Updated to `^[A-Z]{1,5}(\.[A-Z])?$`. Any ticker with more than one dot suffix still won't match.

## CORS with credentials

`main.py` has `allow_origins=["*"]` with `allow_credentials=True`. This combination is rejected by browsers (CORS spec disallows wildcard with credentials). In production, set `allow_origins` to the specific frontend domain. For local dev it works because the frontend and backend are on the same machine.

## Notion API version hardcoded

`app/tools/notion.py` sends `"Notion-Version": "2022-06-28"` in all requests. This is pinned intentionally but may become stale. If Notion responses look wrong or return 400s, check if a newer API version changed the schema.

## Port 8000 stuck on Windows

If `uvicorn` crashes and port 8000 is occupied: `netstat -ano | findstr :8000` to get the PID, then `taskkill /PID <pid> /F`.

## .env not reloaded on uvicorn reload

`--reload-dir app` watches only the `app/` directory. Changes to `.env` require a full server restart (`Ctrl+C`, then rerun). The `--reload` flag does not pick up env file changes.

## session_id vs user_id

Two IDs exist simultaneously:
- `user_id` = `garvis_user_id` localStorage UUID → long-term memory, documents, OAuth tokens
- `session_id` = `garvis_session_id` localStorage UUID → Redis short-term session turns (24h TTL)

Both are separate. A user can have multiple sessions but one user_id. Don't mix them.

## Gemini JSON extraction in memory extractor

`extractor.py` sends a prompt asking for a JSON array. Gemini sometimes wraps it in a markdown code block (` ```json\n[...]\n``` `). The extractor handles this by stripping the first/last lines if they look like fences. If Gemini changes its formatting, this breaks silently (returns empty list).
