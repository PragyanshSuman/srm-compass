# Deploying SRM Compass (Render + Vercel)

Two services:
- **Backend** (FastAPI) → **Render**
- **Frontend** (Next.js) → **Vercel**, which proxies `/api/*` to the Render backend, so the browser only ever talks to the Vercel domain (session cookie stays same-origin).

Deploy the backend first (you need its URL for the frontend).

---

## 1. Backend on Render

**Option A — Blueprint (uses `render.yaml`):**
1. [Render](https://dashboard.render.com) → **New → Blueprint** → pick this repo.
2. It creates the `srm-compass-api` web service. In the service's **Environment**, set:
   - `CHAT_API_KEY` → your Groq key ([console.groq.com/keys](https://console.groq.com/keys))
   - `CORS_ORIGINS` → your Vercel URL (add after step 2, e.g. `https://srm-compass.vercel.app`)
3. Deploy. Note the URL, e.g. `https://srm-compass-api.onrender.com`.

**Option B — manual:** New → **Web Service** → this repo → Root Directory `api`, Build `pip install -r requirements.txt`, Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Add the env vars from `render.yaml` (and generate `API_SECRET_KEY` yourself — any random string works).

Health check: `GET /api/health` → `{"ok": true}`.

> **Free plan notes:** the service sleeps after ~15 min idle (first request is slow), and its disk is ephemeral — logged-in **sessions reset on each redeploy/sleep** (harmless: passwords aren't stored, users just log in again). `API_SECRET_KEY` stays stable, so that's fine. For always-on + persistent sessions, upgrade the instance and add a disk mounted at `api/data`.

---

## 2. Frontend on Vercel

1. [Vercel](https://vercel.com/new) → **Import** this repo.
2. Set **Root Directory** to `frontend` (Vercel auto-detects Next.js).
3. **Environment Variables** → add:
   - `API_URL` = your Render backend URL (e.g. `https://srm-compass-api.onrender.com`)
4. Deploy. You'll get `https://srm-compass.vercel.app`.
5. Go back to Render and set `CORS_ORIGINS` to that Vercel URL, then redeploy the backend.

---

## 3. Verify

- Open the Vercel URL → log in (set `DEMO_MODE=true` temporarily on Render to try with `demo` / any password).
- `https://<vercel-url>/` should load the dashboard; `/api/health` (proxied) should return ok.
- Check the cookie is set on the Vercel domain and you stay logged in across pages.

---

## Environment variables reference

**Backend (Render):**

| Variable | Value |
|---|---|
| `API_SECRET_KEY` | any random string (Render generates one) |
| `DEMO_MODE` | `false` in production |
| `COOKIE_SECURE` | `true` |
| `CORS_ORIGINS` | your Vercel URL |
| `CHAT_API_KEY` | Groq key |
| `CHAT_API_BASE` | `https://api.groq.com/openai/v1` |
| `CHAT_MODEL` | `openai/gpt-oss-120b` |

**Frontend (Vercel):**

| Variable | Value |
|---|---|
| `API_URL` | your Render backend URL |

---

## Scaling note

The backend keeps its cache, rate-limiter and pending-logins **in memory**, and sessions in **SQLite** — so run a **single instance / one worker**. Scaling to multiple instances later means moving sessions to Postgres and shared state to Redis.

## Before a public launch

This app signs in to SRM Academia with students' own credentials. Passwords are never stored and session cookies are encrypted, but a public deployment means handling others' university logins — use HTTPS (both hosts give you this), add a short privacy note, and review SRM's terms of service. For personal use, this is low-risk.
