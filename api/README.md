# SRM Student API

FastAPI backend that signs students in to SRM Academia over plain HTTP (no
browser) and serves their attendance, internal marks, timetable, academic
calendar and an AI chat. The Next.js app in `../frontend` is its client.

## Run locally

```powershell
cd api
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env        # set DEMO_MODE=true to try it; add CHAT_API_KEY for Ask AI
.venv\Scripts\python -m uvicorn app.main:app --port 8000

# in another terminal
cd frontend
npm run dev                   # http://localhost:3000 (proxies /api/* to :8000)
```

With `DEMO_MODE=true`, log in as `demo` with any password to see sample data.

Tests: `.venv\Scripts\python -m pytest -q`

## How login works

1. `GET /accounts/p/10002227248/signin`: Academia sets the `iamcsr` CSRF cookie.
2. `POST /accounts/p/40-10002227248/signin/v2/lookup/<email>`: returns `identifier` and `digest`.
3. `POST .../signin/v2/primary/<identifier>/password`: sets the Zoho session cookies.
   If the account already has 2 active sessions, Academia instead redirects to
   `preannouncement/block-sessions`. The app then offers "Terminate all sessions":
   `DELETE .../webclient/v1/announcement/pre/blocksessions`, then
   `GET .../preannouncement/block-sessions/next` to finish signing in.

The password is used only for step 3 and is never stored. The session
cookies are stored in `data/sessions.db`, encrypted with `API_SECRET_KEY`
(Fernet). The browser gets an opaque token in an httpOnly cookie, and mobile
clients can send the same token as `Authorization: Bearer <token>`. Only a
SHA-256 hash of the token is stored.

Data comes from these Academia pages. Names are auto-discovered from the
portal and can be overridden in `.env`:

| Data | Page |
|---|---|
| Profile, attendance, internal marks | `My_Attendance` |
| Registered courses + slots, batch | `My_Time_Table_2023_24` |
| Slot grid per day order | `Unified_Time_Table_<year>_Batch_<n>` |
| Academic calendar / day orders | `Academic_Planner_<yyyy>_<yy>_<ODD/EVEN>` |

## Semester dates and working days

One academic planner serves every program, so its day orders run until the
last program finishes. Each student's own term comes from the planner's
program-specific entries, e.g.
`Commencement of Classes for - B.Tech - II,III,IV / ...` and
`Last Working Day - B. Tech - II,III,IV / ... (Year)` (Roman numerals are years
of study; `PG Diploma First Year` style also works). The student's program is
read from Academia, and their year from the semester (7 → 4th year), or from
the joining year in the registration number.

- **Working days** are dates with a day order between the student's first and
  last working day (inclusive). *Left* counts the ones after today.
- Outside that range there are no classes for the student, even if the
  calendar shows a day order. Those entries are marked `inTerm: false`.
- Events for other programs are marked `audience: "others"` and left out of
  "Coming up". If no entry matches, the first and last day order in the
  calendar are used (`startFrom` / `endFrom: "calendar"`).

## Endpoints

| Method | Path | |
|---|---|---|
| POST | `/api/auth/login` | `{username, password}`: NetID or full email |
| POST | `/api/auth/terminate-sessions` | `{pendingId}`: after `academia_session_limit`, ends all other Academia sessions and finishes the login, like Academia's "Terminate All Sessions" button |
| POST | `/api/auth/logout` | also ends the Academia session |
| GET | `/api/auth/me` | |
| GET | `/api/sessions` | this student's logged-in devices |
| DELETE | `/api/sessions/{id}` | sign a device out |
| GET | `/api/student/snapshot` | everything (`?refresh=true` skips the 10-min cache) |
| GET | `/api/student/{profile,attendance,marks,timetable,planner}` | slices of the snapshot |
| POST | `/api/student/chat` | `{message, history}` → `{reply}` (open model, see below) |

### Ask AI (chatbot)

The chat uses any **OpenAI-compatible** chat-completions endpoint, so it runs on
a free, open-weights model on GPU/LPU hardware (not slow local CPU). Defaults to
**Groq** serving **GPT-OSS 120B** (OpenAI's open-weight model).

1. Get a free key at https://console.groq.com/keys
2. Put it in `api/.env` as `CHAT_API_KEY=...` and restart the API.

To use a different provider/model, set `CHAT_API_BASE` and `CHAT_MODEL`, e.g.
OpenRouter's free tier:

```
CHAT_API_BASE=https://openrouter.ai/api/v1
CHAT_MODEL=meta-llama/llama-3.3-70b-instruct:free
```

Also works with Together, Cerebras, or a local vLLM/Ollama OpenAI endpoint.
Without a key, `/api/student/chat` returns `chat_unavailable` and the Ask AI
page shows a setup hint.

Errors are `{"error": {"code", "message"}}`. Login codes:
`academia_account_not_found`, `academia_credentials_rejected`,
`academia_captcha_required`, `academia_session_limit` (includes `pendingId`, valid 5 min),
`academia_pending_login_expired`, `academia_unavailable`,
`rate_limited`.
