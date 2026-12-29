# YouTube RAG

Question-answering application for YouTube video transcripts. It fetches captions for a public YouTube video, chunks and embeds the transcript locally with Sentence Transformers and ChromaDB, and generates transcript-grounded answers with Gemini.

## Tech stack

- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic Settings, `youtube-transcript-api`, `sentence-transformers` (`all-MiniLM-L6-v2`), `chromadb`, `google-genai`, `httpx`
- **Frontend:** React, TypeScript, Vite, `react-markdown`
- **Tests & build checks:** `pytest` (backend), `tsc -b && vite build` (frontend)

## Project layout

```text
RAG/
├── backend/
│   ├── app/
│   │   ├── api/routes/       # FastAPI routes (/api/videos/ingest, /search, /chat)
│   │   ├── core/             # Settings and cached service dependencies
│   │   ├── schemas/          # Pydantic request and response models
│   │   ├── services/         # URL parsing, metadata, transcripts, chunking, embeddings, ChromaDB, Gemini
│   │   └── main.py           # FastAPI app, CORS middleware, and GET /health
│   ├── tests/                # Offline unit and route tests
│   └── pyproject.toml        # Python dependencies and pytest config
├── frontend/
│   ├── src/
│   │   ├── components/       # VideoForm, VideoCard, ChatPanel
│   │   ├── services/         # API client (fetch wrapper and error handling)
│   │   └── types/            # TypeScript API contracts
│   ├── package.json          # Frontend scripts and dependencies
│   └── vite.config.ts        # Vite config with /api dev proxy to 127.0.0.1:8002
├── data/chroma/              # Local ChromaDB persistence directory (ignored by Git)
├── .env.example              # Environment variable template
└── .gitignore                # Ignored virtualenvs, builds, local data, and .env files
```

## How the RAG flow works

```text
YouTube URL
    ↓
FastAPI validates URL (youtube_url.py) and fetches public oEmbed metadata + captions
    ↓
Transcript segments are cleaned and split into overlapping timestamped chunks (chunking_service.py)
    ↓
all-MiniLM-L6-v2 embeds chunks → ChromaDB stores them in data/chroma/
    ↓
Questions route to semantic search, ordered opening chunks, or timeline-spread chunks
    ↓
Gemini answers from the retrieved excerpts (with an extractive fallback on transient provider errors)
    ↓
React displays the answer and expandable timestamped source excerpts
```

## Prerequisites

- Python 3.11 or newer (verified with Python 3.14).
- Node.js 20 or newer (verified with Node.js 24).
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey) for chat answers.
- Network access for YouTube metadata/caption retrieval and Gemini API calls.

## Environment variables

Copy `.env.example` to `backend/.env` before starting the backend:

```powershell
Copy-Item .env.example backend\.env
```

Backend variables (read from process environment or `backend/.env`):

- `GEMINI_API_KEY` — Required for `POST /api/videos/chat`. Never commit `backend/.env` or expose this key to the browser.
- `GEMINI_MODEL` — Optional Gemini model name (defaults to `gemini-3.5-flash-lite`).
- `CORS_ORIGINS` — Optional comma-separated list of allowed browser origins (defaults to `http://localhost:5173,http://127.0.0.1:5173`).

Frontend build-time variable (optional):

- `VITE_API_BASE_URL` — Base URL for backend API requests in `frontend/src/services/api.ts` (defaults to `http://127.0.0.1:8002`).

## Run locally

### 1. Start the backend

From the repository root in PowerShell:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8002
```

Verify the server at `http://127.0.0.1:8002/health` (returns `{"status":"ok"}`) or open Swagger UI at `http://127.0.0.1:8002/docs`.

The first `POST /api/videos/ingest` request downloads the `all-MiniLM-L6-v2` Sentence Transformer model once and stores vectors locally in `data/chroma/`.

### 2. Start the frontend

In a second terminal from the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open the URL printed by Vite (normally `http://localhost:5173`).

## API reference

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Confirms the backend process is up (`{"status":"ok"}`). |
| `POST /api/videos/ingest` | Validates a YouTube URL, fetches metadata and captions, chunks and indexes the transcript. |
| `POST /api/videos/search` | Returns matching transcript chunks (`top_k` default `6`, range `1`–`20`) without calling Gemini. |
| `POST /api/videos/chat` | Retrieves transcript evidence (`top_k` default `6` in API schema; `12` from UI) and generates a Gemini-grounded answer. |

Example `POST /api/videos/ingest` body:

```json
{
  "url": "https://www.youtube.com/watch?v=YOUR_VIDEO_ID"
}
```

Example `POST /api/videos/search` or `POST /api/videos/chat` body:

```json
{
  "video_id": "YOUR_VIDEO_ID",
  "question": "What are the main topics?",
  "top_k": 6
}
```

## Verification commands

Backend test suite (uses offline fakes for YouTube and Gemini plus temporary Chroma directories in `backend/.test-artifacts/`):

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Frontend typecheck and production build:

```powershell
cd frontend
npm run build
```

## Deployment notes

- `frontend/` builds as a static Vite SPA (`npm run build` -> `frontend/dist/`) and can be deployed to Vercel (configure `VITE_API_BASE_URL` if pointing to a hosted backend, and include the frontend origin in backend `CORS_ORIGINS`).
- `backend/` stores embeddings in a local ChromaDB directory (`data/chroma/`) and loads `sentence-transformers` locally, so it is intended for local execution or a persistent Python host rather than stateless serverless functions.

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| `Cannot reach the backend` in the browser | Start FastAPI on port `8002` (or set `VITE_API_BASE_URL` and add the frontend origin to `CORS_ORIGINS`). |
| `gemini_not_configured` | Confirm `backend/.env` exists and sets `GEMINI_API_KEY` without quotes. |
| Gemini model-not-found error | Set `GEMINI_MODEL=gemini-3.5-flash-lite` in `backend/.env`. |
| `YouTube temporarily blocked transcript retrieval` | Wait and retry, or try another public captioned video. |
| `Captions are disabled` or transcript unavailable | Choose a video that has public captions available. |

## Known limitations

- Only public YouTube videos with accessible English captions (`languages=("en",)` default in `fetch_transcript`) can be ingested.
- YouTube may rate-limit or block repeated caption requests from a given IP.
- Answers are grounded strictly in retrieved transcript chunks; video frames and comments are not analyzed.
- Local `data/chroma/` storage is single-node local persistence, not a multi-tenant hosted vector database.
