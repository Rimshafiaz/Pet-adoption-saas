# Pet Adoption Platform

A full-stack SaaS platform connecting adopters with animal shelters, focused on **health transparency** and **responsible adoption**. Shelters publish pets with structured health records (vaccinations, checkups, spay/neuter status, medical conditions), and adopters move through a complete adoption application workflow.

> **Status:** in development. Sections marked *planned* describe the intended setup and will be updated as it is built.

## Features

**Adopters:** sign up and log in · browse and filter pets · view pet profiles and health records · save favourites · submit adoption applications · track application status · view adopted pets

**Shelters:** sign up and log in · statistics dashboard · add, edit and archive pets · upload photos · manage vaccinations and health checkups · review applications · approve or reject applicants · mark pets as adopted

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | Next.js (App Router), React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy 2.0, Alembic, uv (dependency management) |
| Database | PostgreSQL (Supabase) |
| Authentication | Supabase Auth (JWT verified by FastAPI) |
| Authorisation | Role-based access control + ownership checks in FastAPI |
| Images | Cloudinary |
| Email (optional) | Resend |
| Infrastructure | Docker, Vercel (frontend), Render (backend, provisional), GitHub Actions |

## Architecture

```
Browser ──▶ Supabase Auth (login, tokens)
   ├──▶ Next.js (UI, session, route guards)
   └──▶ FastAPI (Bearer JWT) ──▶ Supabase Postgres
                              ──▶ Cloudinary
```

FastAPI is a monolith organised as an Onion Architecture, and the only component that reads or writes application data. Supabase Auth handles identity; FastAPI handles permissions.

The backend (`backend/app/`) has four rings, and every dependency points inwards:

| Ring | Responsibility |
|---|---|
| `domain/` | Entities and business rules (e.g. which pets can be edited or archived, health record date rules); plain Python with no framework or database code |
| `application/` | Use cases (`PetService`, `HealthRecordService`, `UserService`), request/response schemas, and the repository interfaces they depend on; each write owns its transaction |
| `infrastructure/` | PostgreSQL tables, SQLAlchemy mapping of the domain entities, repository implementations, configuration and Supabase token verification |
| `api/` | FastAPI routers, authentication and role checks, error responses, and the wiring that connects the application to its infrastructure |

These rules are checked by `backend/tests/test_architecture.py`. Application services can be tested without a database by substituting in-memory repositories (`backend/tests/test_application_services.py`).

## Prerequisites (planned)

- Git
- [uv](https://docs.astral.sh/uv/) (installs and manages Python and backend dependencies; the Python version is pinned in `backend/.python-version`)
- Node.js 20+ and npm
- Docker Desktop (for the backend container and the test database)
- A Supabase project and a Cloudinary account

## Environment variables (planned names; values are never committed)

**Backend (`backend/.env`):**

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Supabase Postgres connection (session pooler) |
| `SUPABASE_URL` | Project URL; FastAPI derives the JWKS URL and expected token issuer from it |
| `ALLOWED_ORIGINS` | CORS allowlist |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Image uploads |
| `RESEND_API_KEY` | Optional email notifications |
| `ENV` | `development` / `production` |

**Frontend (`frontend/.env.local`):**

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Public (anon/publishable) key only |
| `NEXT_PUBLIC_API_URL` | FastAPI base URL |

## Installation and running

**Backend (planned, finalised in T1):**

```bash
cd backend
cp .env.example .env        # then fill in values locally
uv sync                     # creates .venv and installs exactly what uv.lock specifies
uv run uvicorn app.main:app --reload
```

Apply database migrations: `uv run alembic upgrade head`

API docs: http://localhost:8000/docs · Health check: http://localhost:8000/health

Dependencies are defined only in `backend/pyproject.toml` and locked in `backend/uv.lock`. Use `uv add` / `uv remove` to change them; there is no `requirements.txt`.

**Frontend:** *to be written in T7/W1.*

### Development seed data

```bash
cd backend
uv run python -m scripts.seed
```

Creates three fictional shelters (Lahore and Gujranwala) and two adopters as Supabase accounts via public sign-up, then inserts 24 pets with health records and a few adoption applications. It is idempotent: records have fixed IDs and existing rows are never overwritten or deleted, so it can be run repeatedly. Requires `NEXT_PUBLIC_SUPABASE_ANON_KEY` in `frontend/.env.local`; generated account passwords are stored in the git-ignored `backend/.env.test-accounts`.

## Testing

```bash
cd backend
uv run pytest
```

By default the suite runs offline: token verification (with a locally generated signing key) and schema validation. Database-backed tests are skipped unless `TEST_DATABASE_URL` is set, and they only run against a database you explicitly approve as a non-production test target:

```bash
TEST_DATABASE_URL=postgresql+psycopg://... \
TEST_DATABASE_APPROVED_TARGET=user@host:port/database \
uv run pytest
```

`TEST_DATABASE_APPROVED_TARGET` contains no password. Before any test touches the database, the run stops if:
- it isn't set;
- it doesn't match `TEST_DATABASE_URL`;
- the connected server reports a different database or user;
- `ENV` is `production`.

Never point these variables at a production database.

Each database test runs inside a transaction that is always rolled back, so no data is left behind and existing (seed) data is never modified. Tests only make exact claims about records they create, so they pass regardless of existing data. The target database must already be migrated (`uv run alembic upgrade head`).

## Known limitations

- Under active development; not yet deployed.
- One staff account per shelter in the MVP.
- Email notifications (Resend) are optional and, without a verified domain, only reach the account owner's address.
