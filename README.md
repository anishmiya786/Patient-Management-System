# Patient Management System

Full-stack **Patient Management System** built with a **Flask + Flask-RESTX + SQLAlchemy + Alembic + Poetry** REST API (`backend/`) and an **Angular + TypeScript (strict) + Bootstrap 5 + ng-bootstrap** dashboard (`frontend/`).

The backend is the single source of truth: all patient status rules are evaluated server-side, field names remain `snake_case` across the API contract, and the Angular dashboard consumes the API directly.

---

## Live Deployment (Bonus)

- **Frontend Dashboard (Vercel):** https://patient-management-system-lake.vercel.app
- **Backend REST API (Vercel):** https://patient-management-system-api.vercel.app/patients
- **Interactive Swagger UI (Vercel):** https://patient-management-system-api.vercel.app/docs

> **Serverless SQLite note:** On Vercel serverless functions, the SQLite database runs at `/tmp/patients.db` (Alembic migrations run automatically on cold start). Because `/tmp` is ephemeral across serverless cold starts, switch `DATABASE_URL` to a managed database (e.g. Neon Postgres or Turso) for durable production persistence, or run locally via `docker compose up --build` (persisted in a named Docker volume).

---

## Repository Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── __init__.py            # App factory, CORS, Swagger (/docs), error handlers
│   │   ├── config.py              # Environment-based configuration
│   │   ├── exceptions.py          # ValidationError (400), NotFoundError (404)
│   │   ├── extensions.py          # SQLAlchemy 2.0 Base + db
│   │   ├── logging_config.py      # Structured JSON logging (no PII)
│   │   ├── models/                # SQLAlchemy Patient model + enums
│   │   ├── services/              # Status rules engine, validation, PatientService
│   │   └── resources/             # Flask-RESTX namespaces & Swagger models
│   ├── migrations/                # Committed Alembic migration scripts
│   ├── tests/                     # Pytest unit & integration tests (94 passing)
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── entrypoint.sh              # Runs alembic upgrade head -> Gunicorn
│   ├── pyproject.toml & poetry.lock
│   ├── run.py
│   └── vercel.json
├── frontend/
│   ├── src/
│   │   ├── environments/          # Environment-based apiBaseUrl config
│   │   └── app/
│   │       ├── core/              # Models, PatientService, Signals store, error parser
│   │       ├── shared/            # Unrelated Navbar summary, StatusBadge, Toasts, Modal
│   │       └── features/patients/ # List (/patients), Detail (/patients/:id), Form
│   ├── Dockerfile                 # Multi-stage Node 24 build + Nginx SPA runtime
│   ├── nginx.conf                 # SPA fallback (try_files) + security headers
│   └── vercel.json
└── docker-compose.yml
```

---

## Quick Start with Docker (Recommended for Reviewers)

### Option 1 — Run Both Apps with Docker Compose

From the repository root:

```bash
docker compose up --build
```

Once running:
- **Frontend Dashboard:** http://localhost:4200
- **Backend API:** http://127.0.0.1:5000/patients
- **Interactive Swagger UI:** http://127.0.0.1:5000/docs

The backend container automatically runs `alembic upgrade head` on startup and persists the SQLite database in the named Docker volume `backend_data`.

Stop containers:
```bash
docker compose down
```

*(To also remove the persisted SQLite volume: `docker compose down -v`)*

### Option 2 — Build and Run Standalone Dockerfiles

1. **Build and run the backend container:**
   ```bash
   docker build -t pms-backend ./backend
   docker run --rm -p 5000:5000 \
     -e CORS_ORIGINS=http://localhost:4200,http://127.0.0.1:4200 \
     -v pms_backend_data:/app/instance \
     pms-backend
   ```

2. **Build and run the frontend container (in a second terminal):**
   ```bash
   docker build -t pms-frontend --build-arg API_BASE_URL=http://127.0.0.1:5000 ./frontend
   docker run --rm -p 4200:80 pms-frontend
   ```

3. Open **http://localhost:4200** (dashboard) and **http://127.0.0.1:5000/docs** (Swagger UI).

---

## Local Development Setup (Without Docker)

### Prerequisites
- **Python 3.12+** and **Poetry 2.x**
- **Node.js 22.22+ / 24.15+** and **npm**

### 1. Backend Setup & Migrations

```bash
cd backend
cp .env.example .env            # Optional: customize env vars
poetry install
poetry run alembic upgrade head
poetry run python run.py
```

- API base URL: `http://127.0.0.1:5000`
- Swagger UI: `http://127.0.0.1:5000/docs`
- OpenAPI JSON: `http://127.0.0.1:5000/swagger.json`

### 2. Frontend Setup

```bash
cd frontend
npm install
npm start
```

- Angular Dashboard: `http://localhost:4200`

---

## Environment Variables

### Backend (`backend/.env.example`)

| Variable | Default | Description |
| --- | --- | --- |
| `APP_ENV` | `development` | Runtime environment name (`development`, `production`, `testing`) |
| `APP_DEBUG` | `false` | Enable Flask debug mode (`true`/`false`) |
| `APP_HOST` | `127.0.0.1` | Host interface for `run.py` |
| `APP_PORT` | `5000` | HTTP port for Flask / Gunicorn |
| `DATABASE_URL` | `sqlite:///instance/patients.db` | SQLAlchemy database URL (resolved relative to `backend/`) |
| `CORS_ORIGINS` | `http://localhost:4200,http://127.0.0.1:4200` | Comma-separated allowlist of frontend origins |
| `LOG_LEVEL` | `INFO` | Structured JSON log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `MAX_CONTENT_LENGTH_MB` | `1` | Maximum HTTP request payload size in MB (DoS protection) |
| `GUNICORN_WORKERS` | `1` | Gunicorn worker processes in Docker (1 avoids SQLite write lock contention) |
| `GUNICORN_THREADS` | `4` | Gunicorn worker threads per process |

### Frontend (`frontend/src/environments/`)

- `frontend/src/environments/environment.development.ts` — `apiBaseUrl: 'http://127.0.0.1:5000'` (used by `npm start`)
- `frontend/src/environments/environment.ts` — `apiBaseUrl: 'https://patient-management-system-api.vercel.app'` (production / Vercel default; automatically overridden to `http://127.0.0.1:5000` in Docker builds via `--build-arg API_BASE_URL=...`)

---

## Database Migrations (Alembic)

All migrations live in `backend/migrations/`.

```bash
cd backend

# Apply all migrations
poetry run alembic upgrade head

# Check current applied revision
poetry run alembic current

# Verify no model/migration drift
poetry run alembic check

# Generate a new migration after changing SQLAlchemy models
poetry run alembic revision --autogenerate -m "describe change"
```

---

## Running Tests

### Backend (Pytest — 94 tests)

Covers status rules engine unit tests (`REQ-BONUS-001`), Alembic upgrade/downgrade migration tests, CRUD endpoints, validation `400` vs. status `Failed` separation, `PUT` full-replace semantics, `POST /patients/upsert-batch` partial-success & DB-error isolation, server-side search/pagination, security headers, CORS, and Swagger spec validation.

```bash
cd backend
poetry run pytest -v
```

### Frontend (Vitest — 13 tests)

Covers `PatientService` HTTP contract, unrelated top-navbar live status updates via Signals, `/patients` server-side search/pagination/error+retry, `/patients/:id` 404 & retry states, and Reactive Form validation.

```bash
cd frontend
npx ng test --watch=false
```

---

## API Overview & Swagger Synchronization

Interactive OpenAPI documentation is served at **`/docs`** (raw schema at **`/swagger.json`**). All request/response schemas match the `snake_case` contract in the specification:

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/patients` | Plain request returns JSON array ordered by `id` asc; with `search`, `page`, or `per_page` returns `{ items, total, page, per_page, total_pages }` (`400` on invalid params) |
| `POST` | `/patients` | Creates a patient (`201`); rejects client-supplied `id` (`400`); ignores client `status`; computes and stores `Pending` / `Checked` / `Failed` |
| `GET` | `/patients/<id>` | Returns one patient (`200`) or `404` |
| `PUT` | `/patients/<id>` | Full replace of the 5 input fields (`200`); omitted optionals become `null`; ignores `id`, `status`, timestamps; recomputes `status` |
| `DELETE` | `/patients/<id>` | Deletes patient (`204` on success, `404` if unknown) |
| `POST` | `/patients/upsert-batch` | Batch create/update (`200` with `{ success, failed }`, `400` if body is not a JSON list) |

**Swagger/spec note:** Swagger documentation for `GET /patients` explicitly documents both the plain `Patient[]` response and the optional `PaginatedPatients` extension (`search`, `page`, `per_page`). All response models align 1:1 with the frontend TypeScript interfaces in `frontend/src/app/core/models/patient.model.ts`.

---

## Shared State Choice: Angular Signals vs. RxJS `BehaviorSubject`

The top navigation bar (`NavbarComponent`) and the routed patient views (`PatientListComponent`, `PatientDetailComponent`, `PatientFormComponent`) are siblings with **no parent–child relationship**, **no `@Input` / `@Output`**, and **no timer polling**.

We chose **Angular Signals** (`PatientStateService` in `frontend/src/app/core/state/patient-state.service.ts`) over `BehaviorSubject` for shared UI state because:
1. **Fine-grained derived state (`computed()`):** `statusCounts` (`pending`, `checked`, `failed`, `total`) is declared as a pure `computed()` signal over `_patients`, eliminating manual `map()` pipelines and `async` pipe boilerplate.
2. **Zero subscription leaks:** Signal reads in `NavbarComponent` require no `.subscribe()` or teardown logic and integrate natively with `ChangeDetectionStrategy.OnPush`.
3. **Clean division of responsibility:** RxJS `Observable`s remain in `PatientService` and `PatientListComponent` where async streams shine (`HttpClient`, `switchMap` request cancellation on search, `takeUntilDestroyed`), while Signals manage synchronous UI state cleanly.

---

## Assumptions, Additions & Items Left Out

### Assumptions Made
- **Database engine:** Used **SQLite** via SQLAlchemy + Alembic (the assignment requires SQLAlchemy + Alembic without prescribing a specific RDBMS), keeping local and Docker reviewer setup zero-dependency while preserving full `DATABASE_URL` portability.
- **Rule 2 whitespace handling:** Stripped leading/trailing whitespace before checking `len(name.strip()) < 2` so whitespace-only names like `"   "` evaluate to `Failed`.
- **Batch upsert `id: null`:** Treated `"id": null` in `POST /patients/upsert-batch` items as missing `id` (create), while non-integer IDs fail validation for that item. Single `POST /patients` strictly rejects any client-supplied `id` (including `null`) with `400`.
- **HTTP success codes:** Used `201 Created` on `POST /patients`, `200 OK` on `GET`/`PUT`/`POST /patients/upsert-batch`, and `204 No Content` on `DELETE`.
- **UTC datetimes:** Form inputs label and default `check_datetime` in UTC so naive ISO 8601 strings align cleanly with backend Rule 3 UTC comparison.

### Added Beyond the Mandatory Spec
- **Backend test suite (`REQ-BONUS-001`):** 94 Pytest unit & integration tests (status rules, migrations, CRUD, validation, batch upsert, pagination, CORS, security headers, Swagger).
- **Frontend unit tests:** 13 Vitest tests using `HttpClientTesting` and `RouterTestingHarness`.
- **Optional server-side search & pagination (`REQ-BONUS-003`):** `GET /patients?search=&page=&per_page=` used by the Angular list view while keeping plain `GET /patients` returning the raw array.
- **Strict TypeScript (`REQ-BONUS-005`):** `"strict": true`, `"strictTemplates": true`, zero `any` usage.
- **`docker-compose.yml`:** Single-command orchestration with healthchecks and named volume persistence alongside both standalone Dockerfiles.
- **Live full-stack Vercel deployment (`REQ-BONUS-002`):**
  - Frontend: https://patient-management-system-lake.vercel.app
  - Backend API & Swagger UI: https://patient-management-system-api.vercel.app/docs

### Deliberately Left Out
- **Batch Import UI screen (`REQ-BONUS-004`):** Prioritized core CRUD, error handling, server-side search/paging, live deployment, and test coverage; `POST /patients/upsert-batch` is fully implemented, tested, and ready in Swagger + `PatientService`.
