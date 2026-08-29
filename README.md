# CV Tailor — backend

FastAPI backend for the "Tailor" workflow prototyped in `application-tailor-ui.html`:
upload a master CV once, paste a job description, get an adapted CV + match score across
six dimensions, close gaps with reusable answers, generate a cover letter, and export
`.docx` / `.pdf`.

The tailoring pipeline runs on **LangChain (LCEL)** chains (`app/llm/`) against either
Claude (`langchain-anthropic`) or OpenAI (`langchain-openai`). The provider key is supplied
per session (`POST /api/v1/session/llm`, held in Redis with a TTL, never written to disk);
a `.env` key is used as a local-dev fallback.

## Architecture

Layered like `UteRo_backend`: `router → service → repository → model`, async SQLAlchemy 2.0
+ `asyncpg`, Alembic (async), Pydantic v2, `pydantic-settings`.

```
app/
  core/         config, db session, security (JWT + bcrypt), redis cache, deps, utils
  models/       SQLAlchemy models
  schemas/      Pydantic request/response + LLM structured-output models
  repositories/ DB access (staticmethod classes)
  services/     business logic
  llm/          provider factory, prompts, LCEL chains, CV text extraction
  api/v1/       thin routers
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit DB_URL / SECRET_KEY / REDIS_URL

# Postgres + Redis must be running
alembic revision --autogenerate -m "initial schema"
alembic upgrade head

uvicorn app.main:app --reload
```

Open http://localhost:8000/docs.

> **PDF export** uses WeasyPrint, which needs system libraries (`pango`, `cairo`,
> `gdk-pixbuf`). On macOS: `brew install pango`. If unavailable, `.docx` export still works
> and the `.pdf` endpoint returns a clear 501.

## Key flow

1. `POST /api/v1/user/register` → `POST /api/v1/user/login`
2. `POST /api/v1/session/llm` `{ "provider": "claude", "api_key": "sk-ant-..." }`
3. `POST /api/v1/master-cv` (multipart `file`: PDF or DOCX)
4. `POST /api/v1/applications` `{ "job_description": "..." }`
5. `POST /api/v1/applications/{id}/analyse` → adapted CV, changes, flags, six scores, gaps
6. `POST /api/v1/gaps/{gap_id}/answer` `{ "action": "submit", "answer": "..." }`
7. `POST /api/v1/applications/{id}/rebuild`
8. `POST /api/v1/applications/{id}/cover-letter`
9. `POST /api/v1/applications/{id}/documents` `{ "kind": "cv", "fmt": "pdf" }`
10. `GET /api/v1/history`
