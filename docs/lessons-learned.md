# Garvis — Lessons Learned

Hard-won fixes. Read before touching related code.

---

## Identity & User ID

### The two-user-ID problem
**Symptom:** Gmail connected successfully but voice pipeline couldn't find the token.
**Cause:** `useGmailAuth` used Supabase `user?.id`, but `useVoiceSession` always uses a localStorage UUID (`garvis_user_id`). Tokens stored under one ID, looked up under another — never matched.
**Rule:** The canonical user identity throughout the entire app is the localStorage UUID from `getUserId()` in `useVoiceSession`. Everything that needs to match the voice pipeline (Gmail tokens, billing, Qdrant docs) must use this same UUID. Supabase `user.id` is only for Supabase Auth itself.

---

## Supabase

### Use the service_role key on the backend, not the anon key
**Symptom:** Upsert to `user_oauth_tokens` failed with `42501 — new row violates row-level security policy`.
**Cause:** `SUPABASE_KEY` was set to the anon key. Anon key is blocked by RLS because `auth.uid()` is null for server-side requests.
**Rule:** `SUPABASE_KEY` in `backend/.env` must always be the **service_role key** (secret, from Supabase → Settings → API). The anon key goes in `frontend/.env.local` as `NEXT_PUBLIC_SUPABASE_ANON_KEY` only.

### Upsert response codes
PostgREST upsert with `Prefer: resolution=merge-duplicates` can return 200, 201, or 204. Always accept all three as success. Checking only `(200, 201)` silently drops successful 204 responses.

---

## Gmail Integration

### Don't use rephrased_queries as Gmail search terms
**Symptom:** "What are my latest emails?" returned a months-old email.
**Cause:** The intent classifier's `rephrased_queries` contains natural language like `"latest emails"` or `"summarize recent emails"`. When passed directly to Gmail search API, it's treated as a text filter — only returning emails that literally contain those words.
**Rule:** For Gmail, build the search query from `entities` only (person names, topics). If entities is empty, use `in:inbox`. Never pass `rephrased_queries` to Gmail.

### Gmail API snippet vs full body
**Symptom:** Garvis hallucinated email content, inventing people and topics not in the actual emails.
**Cause:** `format=metadata` returns only a ~150-char `snippet`. Gemini treats the truncated snippet as partial information and fills in the rest from its own imagination.
**Rule:** Always fetch with `format=full`. Decode the full body, truncate at 1200 chars. Snippet is a last resort fallback only.

### Base64 padding in Gmail API
Gmail base64url-encoded parts do not include padding. Adding a fixed `"=="` suffix is wrong — it adds exactly 2 chars regardless of actual need, causing decode errors on some messages.
**Rule:** Always compute correct padding: `data + "=" * (-len(data) % 4)`.

### HTML-only emails
Many modern emails have no `text/plain` part — only `text/html`. Falling through without an HTML path returns an empty body, which leads to hallucination.
**Rule:** Body decoder must try: `text/plain` → `text/html` (strip tags) → recurse → snippet fallback.

---

## OAuth Flow

### Next.js route groups strip parentheses from URLs
**Symptom:** `Error 400: redirect_uri_mismatch` / 404 on `/auth/callback`.
**Cause:** `app/(auth)/callback/page.tsx` resolves to URL `/callback`, not `/auth/callback`. Route group names in parentheses are not part of the URL.
**Rule:** To get `/auth/callback`, you need a real `app/auth/callback/` directory, not a route group.

### SUPABASE_KEY must be service_role for server-side Supabase writes
See Supabase section above. Applies to OAuth token storage, memory writes, usage tracking — anything written server-side.

### Backend doesn't hot-reload .env changes
`--reload-dir app` only watches files inside `app/`. Changes to `backend/.env` require a full manual backend restart.

---

## LLM Behavior

### "Synthesize naturally" causes hallucination when context is thin
The system prompt instruction "synthesize sources naturally" combined with short/truncated context causes Gemini to fill gaps with invented details. Always give the model enough actual content (full email bodies, not snippets) so it doesn't need to infer.

### System prompt sentence count beats word count
`"1-3 sentences"` is a more effective brevity constraint than `"under 80 words"`. LLMs reason concretely about sentences; word counts are abstract.

---

## Windows / Environment

### Python version must be 3.11 exactly
`py -3.11` on Windows. 3.12+ breaks some dependencies.

### Port 8000 stuck after crash
```powershell
Get-Process python* | Stop-Process -Force
```

### Backend reload doesn't watch .env
Restart uvicorn manually after any `.env` change. `--reload-dir app` only watches source files.
