# YatraLink Project Structure

This document is a navigation map for the repository. It describes the source structure and the responsibility of each important file. Local secrets, databases, backups, caches, virtual environments, and generated build output are intentionally excluded from the source tree below.

## Repository map

```text
YatraLink/
├── .devcontainer/                 Development-container setup
│   ├── Dockerfile                 Python/Node development image
│   ├── devcontainer.json          VS Code container configuration
│   └── setup.sh                   Container setup commands
├── .github/workflows/
│   └── ci.yml                      Backend and frontend CI checks
├── backend/                       FastAPI backend
│   ├── app/
│   │   ├── main.py                FastAPI application assembly and middleware
│   │   ├── config.py              Environment-backed application settings
│   │   ├── database.py            SQLAlchemy engine, session, and Base
│   │   ├── models.py              User, Provider, Booking models and domain enums
│   │   ├── api/v1/
│   │   │   ├── router.py           Versioned API router registration
│   │   │   └── endpoints/
│   │   │       ├── auth.py         Signup, login, JWT, refresh, logout, /me
│   │   │       ├── admin.py         Admin user/status/role/provider review APIs
│   │   │       ├── providers.py     Provider onboarding, profile, discovery
│   │   │       ├── bookings.py      Booking creation, ownership, status APIs
│   │   │       ├── guides.py        Reserved guide endpoint module
│   │   │       └── health.py        Health endpoint module
│   │   ├── application/
│   │   │   ├── exceptions.py       Application-level business errors
│   │   │   └── services/
│   │   │       ├── auth_service.py Authentication and session business logic
│   │   │       ├── admin_service.py Admin operations and audit writes
│   │   │       ├── provider_service.py Provider onboarding, review, discovery, availability
│   │   │       ├── booking_service.py Booking lifecycle and overlap rules
│   │   │       ├── verification_service.py Provider checks and computed trust
│   │   │       └── review_service.py Completed-booking reviews and ratings
│   │   ├── infrastructure/
│   │   │   ├── repositories/       Persistence/query adapters
│   │   │   │   ├── user_repository.py
│   │   │   │   ├── token_repository.py
│   │   │   │   ├── audit_log_repository.py
│   │   │   │   ├── provider_repository.py
│   │   │   │   ├── availability_repository.py
│   │   │   │   ├── booking_repository.py
│   │   │   │   ├── verification_repository.py
│   │   │   │   ├── review_repository.py
│   │   │   │   └── auth_token_repository.py
│   │   │   ├── mail/               Console/dev mail adapter
│   │   │   │   └── mailer.py
│   │   │   └── security/
│   │   │       ├── jwt_service.py  JWT creation and verification
│   │   │       ├── password_hasher.py Password hashing and verification
│   │   │       └── csrf.py         Refresh-cookie CSRF protection
│   │   ├── schemas/
│   │   │   ├── providers.py        Provider request/response contracts
│   │   │   ├── bookings.py         Availability and booking contracts
│   │   │   ├── verifications.py    Provider verification contracts
│   │   │   └── reviews.py          Review contracts
│   │   └── commands/
│   │       ├── bootstrap_admin.py  Idempotent admin creation command
│   │       └── reset_admin_password.py Admin password reset command
│   ├── alembic/
│   │   ├── env.py                  Alembic configuration from DATABASE_URL
│   │   ├── script.py.mako          Migration template
│   │   └── versions/                Ordered database migrations
│   ├── tests/
│   │   ├── conftest.py             Test database setup
│   │   ├── test_auth.py            Authentication and authorization tests
│   │   ├── test_health.py           Health endpoint tests
│   │   ├── test_services.py         Admin/provider service tests
│   │   ├── test_bookings.py         Availability and booking overlap tests
│   │   └── test_day12_14.py         Verification, auth-token, and review tests
│   ├── alembic.ini                 Alembic project configuration fallback
│   ├── pytest.ini                  Pytest configuration
│   └── .env.example                Safe environment variable template
├── frontend/                      React 19 + TypeScript + Vite frontend
│   ├── src/
│   │   ├── main.tsx                React entry point
│   │   ├── App.tsx                 App shell and lightweight routing
│   │   ├── App.css/index.css       Global and app styling
│   │   ├── components/auth/        Auth modal, forms, role selection, route guard
│   │   ├── lib/
│   │   │   ├── api.ts              Axios client, bearer token, refresh handling
│   │   │   ├── api/auth.ts         Authentication API helpers and types
│   │   │   └── auth.tsx            Auth context and session lifecycle
│   │   └── routes/
│   │       ├── Home.tsx            Landing page
│   │       ├── LoginPage.tsx       Login page
│   │       ├── SignupPage.tsx      Signup page
│   │       ├── AccountPage.tsx     Protected account page
│   │       ├── auth/               Alternate auth route components
│   │       └── provider/           Provider onboarding UI
│   ├── public/                     Public icons and images
│   ├── package.json                Frontend scripts and dependencies
│   ├── package-lock.json           Locked frontend dependency tree
│   ├── vite.config.ts              Vite configuration and API proxy
│   └── tsconfig*.json              TypeScript configurations
├── scripts/
│   ├── setup.sh                    Local environment setup
│   └── run_backend.sh              Backend launcher with port handling
├── docs/
│   └── development.md              Development workflow notes
├── requirements.txt                Python dependencies
├── README.md                       Repository introduction
├── AI_CONTEXT.md                   Existing AI/project context
├── PROJECT_STATUS.md               Existing implementation status
├── DEVELOPMENT_ROADMAP.md          Existing development roadmap
├── LLM_HANDOFF.md                  Existing handoff; intentionally not updated
├── .gitignore                      Shared ignored-file rules
└── YatraOne_Investor_Deck.pptx     Investor presentation
```

## Backend request flow

```text
HTTP request
    ↓
FastAPI endpoint in app/api/v1/endpoints/
    ↓
FastAPI dependencies: database session and authenticated user
    ↓
Application service in app/application/services/
    ↓
Repository/security adapter in app/infrastructure/
    ↓
SQLAlchemy model in app/models.py
    ↓
Database selected by DATABASE_URL
```

Routes should validate HTTP input and translate application errors. Services should own business rules and transaction boundaries. Repositories should own reusable persistence queries. Security adapters should own password, JWT, cookie, and CSRF details.

## Current API groups

All routes are mounted below `/api/v1`.

| Group | Current responsibility |
|---|---|
| `/auth` | Tourist/guide signup and login, access tokens, refresh, logout, `/me` |
| `/providers` | Provider onboarding, current profile, approved-provider discovery/detail |
| `/admin` | Admin user listing/creation, status and role changes, provider review, audit logs |
| `/health` | Application health response |

The booking ORM model and migration foundation now exist, but booking routes and lifecycle services are still part of the next implementation phase.

## Database and migrations

Runtime SQLAlchemy configuration is in [backend/app/database.py](./backend/app/database.py). Settings are loaded from [backend/app/config.py](./backend/app/config.py), with `DATABASE_URL` selecting SQLite or PostgreSQL.

Alembic configuration is in [backend/alembic/env.py](./backend/alembic/env.py), which reads the same `DATABASE_URL` rather than relying on the static value in `alembic.ini`.

Tracked migrations currently cover:

1. Users
2. Provider profiles
3. Authentication security foundation
4. Reconciliation of partially applied authentication schema
5. Provider discovery fields and booking table foundation
6. Provider availability calendar
7. Provider verification and one-use authentication tokens
8. Reviews

Never commit `.env`, SQLite databases, database backups, or runtime cache files. The main [.gitignore](./.gitignore) excludes them while preserving `.env.example`.

## Tests and checks

Run backend checks from `backend/`:

```bash
python -m pytest -q
python -m ruff check .
python -m alembic current
```

Run frontend checks from `frontend/`:

```bash
npm run lint
npm run build
```

The backend test database is configured separately from the development database by the test configuration. Do not use the production or local development database for destructive test setup.

## Local-only files

These may exist on a developer machine but should not be sent to the remote repository:

- `venv/` or `.venv/`
- `.env` files, except `.env.example`
- `backend/yatraone.db` and other SQLite databases
- `*.backup*`, SQLite journal/WAL/SHM files
- `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, coverage output
- `frontend/node_modules/` and generated `frontend/dist/`

The ignore file prevents future tracking. Files already tracked by Git require an explicit `git rm --cached <path>` after confirming the exact path.
