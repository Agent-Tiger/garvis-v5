# Garvis

**A voice-first AI learning companion.** Ask a question out loud and get a short, direct spoken answer, drawing on web search and your own documents.

**[Open the live site](https://garvis-v5-4tu4.vercel.app)**

![Garvis home page](docs/screenshot.jpg)

## How a question is answered

```
browser mic ─► speech to text (Deepgram)
            ─► intent routing + memory, run in parallel
            ─► tools: web search, your documents, financial data, integrations
            ─► answer (Gemini) ─► speech (Cartesia) ─► streamed back
```

The transcript, the text and the audio stream to the browser in stages, so something appears while the rest is still being produced.

## Highlights

- **Hands-free mode** with voice activity detection in the browser, noise rejection, and the ability to interrupt it mid-sentence.
- **Intent routing** so each question uses only the tools it needs.
- **A fixed personality:** no filler, one to three sentences by default.
- Document upload and retrieval, memory, usage limits and billing, and routes for Gmail, Calendar, Notion and Slack. Maturity varies; see `docs/what-works-now.md`.

## Stack

FastAPI (Python 3.11) · Next.js · Supabase · Qdrant (vectors) · Upstash Redis

## Run it

```bash
cd backend
py -3.11 -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # add your own API keys
python -m uvicorn app.main:app --port 8000 --reload-dir app

cd ../frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Developed on Windows. The earlier prototype is [garvis](https://github.com/Agent-Tiger/garvis).

---

Made by [Hamza Usman](https://www.hamzau.xyz/) · [more projects](https://github.com/Agent-Tiger)
