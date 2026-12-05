# Situdex

Situdex is an AI research platform for students: search journals (Semantic Scholar + OpenAlex), assess source credibility with an objective rubric, and export results — credibility-first, built for the ILMUcode Jom Bina Hackathon (team TATAU NAMA BUATAPA).

**Status**: hackathon skeleton. Milestone Dec 1–2 (kick-off + deploy skeleton). Deadline: **8 Dec 2026, 12:00 MYT**.

## Quickstart

**Backend** (FastAPI):

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn app.main:app --reload
```

Backend runs at http://localhost:8000 — interactive API docs at http://localhost:8000/docs

**Frontend** (Next.js, repo root):

```bash
npm install
npm run dev
```

Frontend runs at http://localhost:3000

**Environment**: copy `.env.example` to `.env` and fill in API keys later (keys never committed).

## Repo layout

| Path | Contents |
|---|---|
| `/` (root) | Next.js + TypeScript + Tailwind frontend (`/src`) |
| `/backend` | FastAPI backend (`/backend/app`) |
| `/docs` | PRD + logs |
| `.lead` | internal build evidence (not part of the product) |

## API endpoints (backend, port 8000)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | health check |
| POST | `/api/search` | journal search (stub: returns 3 sample papers) |
| POST | `/api/credibility` | credibility rubric check |
| GET | `/api/export?format=md\|pdf` | export results (md works; pdf is a 501 stub) |

## Branch ownership

| Member | Branch |
|---|---|
| Teuku Khalis Alfaruq | `feat/core-backend` |
| Harry Gunawan | `ui/frontend-polish` |
| Jonathan Matthew Ferdinand | `docs/planning-and-logs` |
| Presley Yee | `chore/qa-and-deploy` |

## QA e2e reruns — reset DB first

Reset DB (DROP SCHEMA / hapus file sqlite) WAJIB sebelum rerun e2e — user
fixture (user_a/b@example.test) tersisa dari run lama menyebabkan signup 409
(QA-015, by design).
