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
- Node.js 22.15+ and npm (the frontend test runner uses `module.registerHooks`)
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

**Frontend:** see [`frontend/README.md`](frontend/README.md) (`npm install`, then `npm run dev` with the API running on `NEXT_PUBLIC_API_URL`).

### Development seed data

```bash
cd backend
uv run python -m scripts.seed
```

Creates three fictional shelters (Lahore and Gujranwala) and two adopters as Supabase accounts via public sign-up, then inserts 24 pets with health records and a few adoption applications. It is idempotent: records have fixed IDs and existing rows are never overwritten or deleted, so it can be run repeatedly. Requires `NEXT_PUBLIC_SUPABASE_ANON_KEY` in `frontend/.env.local`; generated account passwords are stored in the git-ignored `backend/.env.test-accounts`.

### Cleaning up orphaned photos

If storage cleanup fails after an upload or delete, an image can remain in Cloudinary with no `pet_photos` row (a WARNING log line names it). The reconciliation script finds these:

```bash
cd backend
uv run python -m scripts.reconcile_photos
```

The default is a dry run: it lists images under `pet-adoption/{ENV}/`, compares them with every `cloudinary_public_id` in the database (over a read-only connection) and reports orphans without deleting anything. It also prints a confirmation target such as `development@db.example.com:5432/postgres` (environment, host, port and the database name reported by the server; never credentials).

To delete, pass that exact target:

```bash
uv run python -m scripts.reconcile_photos --delete --expected-target 'development@db.example.com:5432/postgres'
```

Only images under the current environment's prefix, unreferenced by any row and at least one hour old are deleted. Deletion is refused if the target does not match the connected database, if the database identity cannot be verified (the URL must include an explicit host and port), or if the database references no images under the prefix while Cloudinary holds some (a sign of the wrong database). Any configuration, database or listing failure stops the run before anything is deleted.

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

The adoption concurrency tests are the exception: they need committed rows visible to parallel connections, so they insert a temporary pet and applications and always delete them afterwards. On a disposable database (see below) they also create, and then delete, their own shelter and adopter accounts. On any other database they reuse existing seed accounts and fail with a clear message if none exist.

### Docker test database

A disposable PostgreSQL 17 database runs in Docker. Its data lives in memory and disappears when the container stops. It's created with a stub `auth.users` table, the `anon` and `authenticated` roles (no login), and a `test_support.disposable_database` marker. The tests check this marker before creating their own accounts, in addition to all the guards above.

1. Create `.env.test-db` in the repository root. It's ignored by Git; never commit it. Use `.env.test-db.example` for the variable names and generate the password locally, for example with `openssl rand -hex 24`.
2. Start the database, then build the API image, apply the migrations once and start the API:

   ```bash
   docker compose --profile test up -d --wait test-db
   docker compose --profile test up -d --build api
   curl http://127.0.0.1:8001/health
   ```

   Keep `--build`: without it Compose reuses the existing image, and the API and migrations run stale backend code after changes. `api` starts only after the one-off `migrate` service has run `alembic upgrade head` and `alembic check` successfully. Both ports (`54329` for the database, `8001` for the API) are bound to `127.0.0.1` only.
3. Run the tests against it, loading the password from the file:

   ```bash
   set -a; . ./.env.test-db; set +a
   cd backend
   TEST_DATABASE_URL="postgresql+psycopg://$POSTGRES_USER:$POSTGRES_PASSWORD@127.0.0.1:54329/$POSTGRES_DB" \
   TEST_DATABASE_APPROVED_TARGET="$POSTGRES_USER@127.0.0.1:54329/$POSTGRES_DB" \
   ENV=test uv run pytest
   ```

4. Optionally run the end-to-end smoke test: a shelter creates a pet, adds health records and a photo; an adopter favourites it and applies; the shelter approves and marks it adopted; the dashboard and the adopter's pages are checked. Run it from the `backend/` directory you're already in after step 3:

   ```bash
   uv run python -m scripts.e2e_smoke --expected-cloud <your-dev-cloud-name>
   ```

   It runs the API in-process against the Docker test database only (it reads `.env.test-db`, connects to `127.0.0.1:54329` and refuses to run without the disposable marker or when `ENV` is `production`). Authentication uses test accounts created for the run, so JWT verification itself is not exercised here (it's covered by `tests/test_security.py`). The photo is uploaded to Cloudinary under `pet-adoption/test/`, so the configured cloud must match `--expected-cloud`. Everything it creates, including the Cloudinary asset, is deleted in a `finally` block, and the run fails if anything is left behind.

To build only the backend image: `docker build -t pet-adoption-api backend`. The image runs as a non-root user and contains only the application code, migrations and runtime dependencies.

## Known limitations

- Under active development; not yet deployed.
- One staff account per shelter in the MVP.
- Email notifications (Resend) are optional and, without a verified domain, only reach the account owner's address.
