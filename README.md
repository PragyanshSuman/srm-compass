<div align="center">

# 🎓 SRM Portal

### A faster, cleaner student dashboard for SRMIST

Log in with your **SRM Academia** account and see your timetable, attendance, marks, courses and academic calendar in one modern, responsive app — plus an AI assistant that answers questions about *your own* data.

![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=next.js&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-0.11x-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-f59e0b.svg)

### [🔴 Live demo → srm-compass-sigma.vercel.app](https://srm-compass-sigma.vercel.app)

<img src="docs/screenshots/dashboard-light.png" alt="SRM Portal dashboard" width="100%" />

</div>

---

## ✨ Features

- **📊 Smart dashboard** — "right now / next class" live card, semester progress ring, weekly timetable, today's schedule, mini-calendar and upcoming events at a glance.
- **🕒 Attendance** — per-course percentages with an interactive *"how many classes can I skip?"* planner (attend / miss simulator).
- **🗓️ Timetable** — a colour-coded weekly grid mapped to your real day orders, plus a day list view. **Export to `.ics`** and import into Google / Apple Calendar with a reminder before every class.
- **📚 Courses** — credits by category, faculty, rooms, slots and periods per cycle.
- **🧮 GPA calculator** — pick your expected grades and get a live, credit-weighted SGPA estimate.
- **📅 Planner** — the official academic calendar (day orders, holidays) with your own notes and deadlines on top.
- **🤖 Ask AI** — a chatbot that answers questions about *your* attendance, marks, timetable and calendar, running on a **free, open-weights model**.
- **⌨️ Command palette** — press <kbd>Ctrl</kbd>/<kbd>⌘</kbd> + <kbd>K</kbd> to jump to any page, course or action.
- **🌗 Light & dark themes** — a polished, consistent design system across every page, with your preference remembered.
- **🧠 Program-aware term logic** — figures out *your* first/last working day from the shared calendar, so "working days left" and "classes over" are correct for your program and year.

---

## 📸 Screenshots

| Weekly timetable | Dark mode |
|---|---|
| ![Timetable](docs/screenshots/timetable-light.png) | ![Dark theme](docs/screenshots/dashboard-dark.png) |

<sub>Light and dark themes throughout, fully responsive.</sub>

---

## 🧠 How it works

**Login (no browser needed).** The backend signs in to SRM Academia (a Zoho Creator portal) over plain HTTP, using Zoho's two-step IAM flow:

1. `GET` the sign-in page → receive the CSRF cookie
2. `POST …/lookup/<email>` → get an identifier
3. `POST …/password` → receive the session cookies

Your **password is used only for step 3 and is never stored.** The session cookies are kept **encrypted at rest** (Fernet), and the browser only ever holds an opaque session token (httpOnly cookie, or a Bearer token for mobile clients). If Academia reports its "too many sessions" limit, the app offers the same **"Terminate all sessions"** option you'd see on Academia itself.

**Data** is parsed from your Academia pages (attendance, course list, the batch timetable grid, and the academic planner) with resilient, header-based table parsing — so small layout changes between semesters don't break it.

**Ask AI** sends a trimmed snapshot of *your* data to any OpenAI-compatible chat endpoint and streams back answers — grounded strictly in your data, so it won't invent marks or dates.

---

## 🛠️ Tech stack

| Layer | Tech |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4 |
| Backend | FastAPI, httpx (async), BeautifulSoup + html5lib, Fernet (cryptography), SQLite |
| AI | Any OpenAI-compatible endpoint — defaults to **Groq** serving **GPT-OSS-120B** (free tier) |
| Tooling | pytest, ESLint, `uvicorn` |

No headless browser and no Selenium — pure async HTTP, so it's light and cheap to host.

---

## 🚀 Getting started

**Prerequisites:** Python 3.12+, Node.js 20+.

### 1. Backend (API)

```bash
cd api
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows
# source .venv/bin/activate && pip install -r requirements.txt   # macOS/Linux

cp .env.example .env        # then edit .env (see Configuration)
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                 # http://localhost:3000
```

> Open **http://localhost:3000** (use `localhost`, not `127.0.0.1`, in dev).

### 3. Try it without an account

Set `DEMO_MODE=true` in `api/.env`, then log in with username **`demo`** and any password to explore the app with realistic sample data.

To use a real account, log in with your **SRM NetID** (e.g. `ab1234`) or full email and your Academia password.

---

## ⚙️ Configuration

All backend settings live in `api/.env` (see `api/.env.example`):

| Variable | Description |
|---|---|
| `API_SECRET_KEY` | Fernet key that encrypts stored session cookies. **Required in production** — generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `CHAT_API_KEY` | Key for the AI chat (free from [console.groq.com](https://console.groq.com/keys)) |
| `CHAT_API_BASE` | OpenAI-compatible endpoint (default: Groq) |
| `CHAT_MODEL` | Model id (default: `openai/gpt-oss-120b`) |
| `DEMO_MODE` | `true` enables the `demo` login (keep `false` in production) |
| `COOKIE_SECURE` | `true` when served over HTTPS |
| `CORS_ORIGINS` | Comma-separated allowed origins |
| `SESSION_TTL_DAYS`, `CACHE_TTL_SECONDS`, `LOGIN_RATE_PER_MINUTE` | Sensible defaults provided |

Frontend: `frontend/.env.example` → `API_URL` (where `/api/*` is proxied).

---

## 🧪 Tests

```bash
cd api
.venv/Scripts/python -m pytest -q
```

Covers the Academia login flow, HTML parsers, the per-student term logic, the API routes, and the AI chat client.

---

## 🚀 Deployment

Deploy the backend on **Render** and the frontend on **Vercel** — see **[DEPLOY.md](DEPLOY.md)** for step-by-step instructions (`render.yaml` blueprint included).

## 🔒 Security & privacy

- Your Academia **password is never stored** — it's used once to sign in, then discarded.
- Session cookies are **encrypted at rest** with Fernet; the browser holds only an opaque, hashed token.
- Login is **rate-limited**, and you can view and revoke your logged-in **devices** from Profile.
- This is an **unofficial** tool. Running it against Academia uses your own credentials at your own discretion; review SRM's terms before deploying it for anyone other than yourself.

---

## 🗺️ Roadmap

- 📈 **CGPA, grade history, exam timetable & fees** — these live on the separate SRM *Student Portal* (which has a captcha/anti-bot login), planned via an opt-in browser extension rather than credential scraping.
- ✅ **Tasks / assignment tracker** with due dates and course tags.
- 🔔 **Class reminders** via browser notifications.

> Note: attendance & internal marks come from an Academia page that SRM sometimes switches off ("Page inaccessible"). The app detects this and shows a clear notice instead of failing — the data returns automatically when SRM re-enables it.

---

## ⚠️ Disclaimer

This project is **not affiliated with, endorsed by, or connected to SRM Institute of Science and Technology.** It is an independent, educational student-built tool. "SRM" and related names belong to their respective owners. Use responsibly and at your own risk.

---

## 📄 License

[MIT](LICENSE) © Pragyansh Suman
