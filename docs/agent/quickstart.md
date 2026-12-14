# Quickstart Guide

> Essential commands to build, run, and test Resume Matcher.

## Prerequisites

- Node.js 18+
- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (Python package manager)

## Installation

```bash
npm run setup      # Installs frontend (npm) + backend (uv sync), creates apps/backend/.env
```

## Development

```bash
npm run dev           # Start both servers
npm run dev:backend   # FastAPI on :8000
npm run dev:frontend  # Next.js on :3000
```

## Quality Checks

```bash
npm run lint     # Lint frontend
npm run format   # Prettier
```

## Backend Commands

```bash
cd apps/backend
uv run uvicorn app.main:app --reload --port 8000
uv run pytest
```

## Environment Setup

```bash
# Backend
cp apps/backend/.env.example apps/backend/.env

# Frontend
cp apps/frontend/.env.sample apps/frontend/.env.local
```

## First-Time Setup

1. Open http://localhost:3000/settings
2. Select AI provider + enter API key
3. Click "Test Connection"
4. Upload your first resume!

## Offline CV scoring (no API key)

```bash
npm run score   # Scores every file in my-files/cv against every file in my-files/job-ads
```

Code: `apps/backend/app/services/keyword_score.py` (scoring) and
`apps/backend/app/cli/score.py` (CLI). Reports go to the gitignored
`my-files/results/`. See `HOW-ANN-RUNS-THIS.md` for the user guide.
