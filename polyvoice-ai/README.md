# PolyVoice AI

Multilingual speech transcription and translation platform (English, Yoruba, Igbo,
Hausa, French, German). Monorepo with a FastAPI backend and a Next.js frontend.

> **Scope note:** This repo is a working, deployable MVP covering the full
> pipeline — auth, record/upload, transcription, translation, export, history,
> dashboard UI, dark mode — end to end. Heavier NLP features (sentiment,
> summarization, keyword extraction, action items, meeting notes, question
> extraction) are wired up through one pluggable AI-enrichment endpoint that
> calls an LLM, rather than six separate bespoke models — see
> [`docs/roadmap.md`](docs/roadmap.md) for what's stubbed vs. production-hardened
> and what to build next (speaker diarization, fine-tuned ASR for Yoruba/Igbo/Hausa,
> streaming transcription, etc.).

## 1. Why the frontend is on Vercel but the backend is NOT

This matters enough to say up front, because it changes the deployment steps below:

**Vercel is excellent for the Next.js frontend.** Deploy it there directly.

**Vercel is a poor fit for this FastAPI backend**, because:
- Vercel serverless functions have execution/payload limits and no persistent
  filesystem — `faster-whisper` needs to load a multi-hundred-MB model into
  memory and keep it warm between requests, which serverless cold-starts fight against.
- Whisper transcription of anything beyond a few seconds of audio will exceed
  Vercel's function timeout on all but Enterprise plans.
- WebSocket/streaming transcription (a stated performance goal) needs a
  long-lived process, which serverless functions are not.

**So:** deploy the frontend to **Vercel**, and deploy the FastAPI backend to a
host built for long-running Python processes — **Render, Railway, Fly.io, or
a plain Docker-capable VPS** all work well and are covered below. Pick Render
if you want the fastest path to "it's live."

## 2. Repository layout

```
polyvoice-ai/
├── backend/                 FastAPI app (transcription, translation, export, auth, AI)
│   ├── app/
│   │   ├── main.py           App entrypoint, CORS, rate limiting, routers
│   │   ├── core/              config.py (settings), security.py (JWT/password hashing)
│   │   ├── db/                 SQLAlchemy engine/session
│   │   ├── models/            ORM models (User, Transcript, Translation)
│   │   ├── schemas/            Pydantic request/response models
│   │   ├── services/           transcription_service, translation_service,
│   │   │                       export_service, ai_enrichment_service, storage_service
│   │   └── api/routes/         auth.py, transcribe.py, translate.py, export.py, ai.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/                 Next.js 14 (App Router) + TypeScript + Tailwind
│   ├── app/                  pages: /, /login, /dashboard, /history
│   ├── components/           Recorder, TranscriptPanel, TranslationPanel, Navbar
│   ├── lib/                   api.ts (typed client), auth-context.tsx
│   ├── package.json
│   └── vercel.json
├── docker-compose.yml        Local dev: Postgres + backend + frontend together
├── .github/workflows/ci.yml  CI: backend pytest + frontend build
└── docs/                     Architecture, DB schema, API reference, roadmap
```

## 3. Architecture at a glance

```
┌──────────────┐     HTTPS/JSON     ┌───────────────────┐     SQL      ┌────────────┐
│  Next.js UI  │ ─────────────────► │   FastAPI backend  │ ───────────► │ PostgreSQL │
│  (Vercel)    │ ◄───────────────── │  (Render/Fly/VPS)   │ ◄─────────── └────────────┘
└──────────────┘   JWT bearer auth  └───────────────────┘
                                            │      │
                                            │      └──► Object storage (S3/R2) for audio
                                            │
                                            └──► faster-whisper (STT) + translation
                                                 provider (Google/NLLB) + LLM enrichment
```

Request flow for a single "record → transcript → translate" cycle:
1. Browser records audio (MediaRecorder) or accepts a file upload.
2. Frontend `POST /api/transcribe` (multipart) with the JWT bearer token.
3. Backend stores the raw audio in object storage, runs faster-whisper with
   voice-activity-detection filtering, and persists the transcript row.
4. Frontend `POST /api/translate` with the transcript id + target languages;
   backend fills in `Translation` rows and returns the updated transcript.
5. Frontend can request exports (`GET /api/export/{id}/{fmt}`) or AI
   enrichment (`POST /api/ai/enrich`) against the same transcript id at any time.

## 4. Database schema

```
users            id (uuid, pk), email (unique), hashed_password, full_name,
                 role (admin|user), is_active, created_at

transcripts      id (uuid, pk), owner_id (fk → users.id), title, source_type,
                 audio_url, detected_language, text, status, created_at

translations     id (uuid, pk), transcript_id (fk → transcripts.id),
                 target_language, text, created_at
```

## 5. API reference (summary — full interactive docs at `/docs` once deployed)

| Method | Path                          | Purpose                                   |
|--------|-------------------------------|--------------------------------------------|
| POST   | `/api/auth/register`          | Create a user account                      |
| POST   | `/api/auth/login`              | OAuth2 password flow → JWT                 |
| POST   | `/api/transcribe`              | Upload audio, returns completed transcript |
| GET    | `/api/transcribe`               | List the caller's transcripts (history)    |
| GET    | `/api/transcribe/{id}`          | Fetch one transcript                       |
| POST   | `/api/translate`                | Translate a transcript into N languages    |
| GET    | `/api/export/{id}/{fmt}`        | Download txt/pdf/docx/srt/vtt              |
| POST   | `/api/ai/enrich`                | summary/keywords/sentiment/action_items/... |
| GET    | `/health`                        | Liveness check for load balancers          |

FastAPI auto-generates OpenAPI docs at `/docs` and `/redoc` — no hand-written
API doc to keep in sync.

## 6. Local development

```bash
git clone <your-repo-url>
cd polyvoice-ai

# Backend
cp backend/.env.example backend/.env   # edit SECRET_KEY, DATABASE_URL, etc.
cp frontend/.env.local.example frontend/.env.local

docker compose up --build
# frontend → http://localhost:3000
# backend  → http://localhost:8000/docs
```

Or without Docker:
```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

---

## 7. Deployment — step by step

### 7.1 Push the code to GitHub

```bash
cd polyvoice-ai
git init
git add .
git commit -m "Initial PolyVoice AI commit"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

### 7.2 Deploy the backend first (Render — recommended path)

You need the backend's live URL before configuring the frontend, so do this first.

1. Go to [render.com](https://render.com) → **New → Web Service** → connect your GitHub repo.
2. Set **Root Directory** to `backend`.
3. **Environment:** Docker (Render will use `backend/Dockerfile` automatically).
4. **Instance type:** at least 1 GB RAM (faster-whisper's `base` model needs headroom); 2 GB+ recommended.
5. Add a **PostgreSQL** instance: Render dashboard → **New → PostgreSQL** (free/starter tier is fine to begin). Copy its **Internal Database URL**.
6. Add a bucket for audio storage: use Cloudflare R2, Backblaze B2, or AWS S3 — any S3-compatible option works. Create a bucket and an access key/secret.
7. Set the backend's environment variables (Render dashboard → your service → **Environment**), copying from `backend/.env.example`:
   - `SECRET_KEY` — generate with `openssl rand -hex 32`
   - `DATABASE_URL` — the Postgres Internal Database URL from step 5
   - `ALLOWED_ORIGINS` — leave a placeholder for now (e.g. `http://localhost:3000`); you'll update this in 7.4 once you have the real Vercel URL
   - `WHISPER_MODEL_SIZE=base`, `WHISPER_DEVICE=cpu`, `WHISPER_COMPUTE_TYPE=int8`
   - `TRANSLATION_PROVIDER=google` (or `nllb` — see trade-offs in `translation_service.py`)
   - `STORAGE_*` values from step 6
   - `ANTHROPIC_API_KEY` — only needed if you want the AI-enrichment endpoint (summary/sentiment/etc.) to work
8. Deploy. Once live, note the service URL, e.g. `https://polyvoice-backend.onrender.com`.
9. Run database migrations (first deploy only, since `main.py` only auto-creates
   tables when `ENVIRONMENT=development`):
   - Easiest: temporarily set `ENVIRONMENT=development` in Render's env vars,
     redeploy once (tables get created on startup), then set it back to
     `production` and redeploy again.
   - Proper way: set up Alembic migrations (`alembic revision --autogenerate`, `alembic upgrade head`) and run them via Render's shell or a one-off job.
10. Verify: visit `https://<your-backend>.onrender.com/health` and `/docs`.

**Alternatives to Render**, same general idea (Dockerfile-based deploy, add
Postgres, set env vars): [Railway](https://railway.app), [Fly.io](https://fly.io)
(`fly launch` from the `backend/` directory), or any VPS running Docker:
```bash
# On a plain Linux server with Docker installed
git clone <your-repo-url> && cd polyvoice-ai
cp backend/.env.example backend/.env   # fill in real values
docker compose up -d --build
# put nginx or Caddy in front for TLS termination on your domain
```

### 7.3 Deploy the frontend to Vercel

1. Go to [vercel.com](https://vercel.com) → **Add New → Project** → import the same GitHub repo.
2. Set **Root Directory** to `frontend` (Vercel auto-detects Next.js).
3. Under **Environment Variables**, add:
   - `NEXT_PUBLIC_API_URL` = the backend URL from step 7.2 (e.g. `https://polyvoice-backend.onrender.com`)
4. Click **Deploy**. Vercel builds and gives you a URL like `https://polyvoice-ai.vercel.app`.

### 7.4 Close the loop: update backend CORS

Go back to your backend host's environment variables and set:
```
ALLOWED_ORIGINS=https://polyvoice-ai.vercel.app
```
(add your custom domain here too, comma-separated, once you attach one). Redeploy the backend so the new CORS origin takes effect.

### 7.5 Smoke test

1. Open the Vercel URL, register an account, log in.
2. Upload a short audio clip → confirm a transcript appears.
3. Select a target language and translate → confirm translated text appears.
4. Try one export format (e.g. TXT) → confirm the file downloads.
5. Check `/history` shows the transcript and search filters it.

### 7.6 Optional: Kubernetes

A minimal path for teams already on k8s: build and push both Docker images
(`backend/Dockerfile`, `frontend/Dockerfile`) to a registry, then define
a `Deployment` + `Service` for each, a `Secret` for the backend env vars, and
an `Ingress` (or keep the frontend on Vercel and only run the backend in
your cluster — perfectly fine to mix). This is intentionally not fully
scaffolded here since most teams' k8s setups differ enough (Helm vs. plain
manifests, ingress controller choice, cert-manager, etc.) that a generic
template would need rework anyway — flag it if you want this filled in for
your specific cluster.

---

## 8. Security checklist already in place

- JWT bearer auth (`python-jose`) + bcrypt password hashing (`passlib`)
- Role field on `User` for RBAC (`admin` / `user`), enforced via `require_role` dependency
- CORS restricted to explicit `ALLOWED_ORIGINS`
- Per-IP rate limiting (`slowapi`) on all routes, configurable via `RATE_LIMIT`
- File-type allowlist on upload (mp3/wav/m4a/aac/flac only)
- Global unhandled-exception handler (never leaks stack traces to clients)
- Basic request audit logging (method, path, status, IP) — swap in structured
  logging (e.g. `structlog` → a log aggregator) for real production audit trails
- Encryption in transit via HTTPS (handled by Vercel + Render/Fly/nginx-TLS automatically)
- Encryption at rest: delegate to your Postgres provider's disk encryption and
  your object storage provider's server-side encryption (both on by default on Render/AWS/R2)

## 9. Testing strategy (recommended, not fully implemented in this MVP)

- **Unit:** `pytest` against `services/` (translation mapping, export byte
  output, JWT encode/decode) with mocked external calls.
- **Integration:** `httpx.AsyncClient` against the FastAPI app with a test
  Postgres (or SQLite for speed) to exercise auth → transcribe → translate → export.
- **E2E:** Playwright against the deployed Vercel preview URL, driving the
  actual record/upload → transcript → translate → export flow.
- CI scaffold for this already exists in `.github/workflows/ci.yml`; add the
  actual test files under `backend/tests/` and `frontend/tests/` as you write them.

See [`docs/roadmap.md`](docs/roadmap.md) for future enhancements (speaker
diarization, streaming transcription, fine-tuned ASR for Yoruba/Igbo/Hausa,
more export/report formats, admin dashboard, multi-tenant orgs).
