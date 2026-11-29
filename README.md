# Garvis

**[Open the live site](https://garvis-v5-4tu4-agent-tigers-projects.vercel.app)**

A voice-first AI learning companion. You speak, and Garvis answers out loud, briefly and without filler.

## How a request flows

```
browser mic  ->  speech to text (Deepgram)
             ->  intent routing + memory, in parallel
             ->  tools (web search, documents, integrations)
             ->  response (Gemini)  ->  speech (Cartesia)  ->  streamed back
```

Transcript, text and audio stream to the browser in stages, so something appears quickly.

## Features

- Click-to-talk and a hands-free mode with voice activity detection and interruption.
- Web search, document upload and retrieval, and memory across a conversation.
- Integration routes for Gmail, Calendar, Notion and Slack, plus usage limits and billing. Their state varies; see `docs/what-works-now.md`.

## Stack

FastAPI (Python 3.11), Next.js, Supabase, Qdrant and Upstash Redis.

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

Developed on Windows. Documentation is in `docs/`. This is the current version; `garvis` is the earlier prototype.

## Author

[Hamza Usman](https://www.hamzau.xyz/) · [GitHub](https://github.com/Agent-Tiger) · [LinkedIn](https://linkedin.com/in/hamza~usman/) · [X](https://x.com/hamzzausman)
