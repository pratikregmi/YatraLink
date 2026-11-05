# YatraLink AI Context

## Purpose

YatraLink (the product copy also uses “YatraOne” in older documentation) is a Nepal-focused tourism marketplace intended to connect travelers with local guides, trekking professionals, drivers, and other service providers. The repository currently implements the foundation and authentication slice, not the marketplace described in the product vision.

## Technology stack

- Backend: Python, FastAPI, SQLAlchemy 2, Pydantic 2, Alembic, SQLite by default, PostgreSQL driver available.
- Authentication: bcrypt password hashing, PyJWT access and refresh tokens, HTTP-only refresh-token cookie, bearer access token.
- Frontend: React 19, TypeScript, Vite, Axios, plain CSS, browser History API for lightweight client-side navigation.
- Quality tooling: pytest, FastAPI TestClient, Ruff, TypeScript build, Oxlint, GitHub Actions.
- Local setup: `.devcontainer/` targets Python 3.12 and Node 22; CI uses Python 3.12 and Node 20.

## Architecture

The backend is a versioned FastAPI API mounted at `/api/v1`. `app.main` creates the application, configures CORS, creates SQLAlchemy metadata at startup, and includes the API router. Endpoint modules provide authentication and provider onboarding. SQLAlchemy models live in one module and Alembic owns the tracked migrations.

The frontend is a single Vite React application. `App.tsx` renders the landing page and switches between pages using `window.history.pushState` and local pathname state. `AuthProvider` bootstraps a session, stores the access token in `sessionStorage`, refreshes through the HTTP-only cookie, and exposes login/signup/logout state. Axios adds bearer tokens and retries 401 responses through `/auth/refresh`.

The working frontend-to-backend flows are:

1. Tourist or guide signup/login calls the matching `/api/v1/auth/...` endpoint.
2. Login receives an access token and an HTTP-only refresh cookie.
3. The frontend stores the access token in session storage and calls `/auth/me`.
4. `/account` is protected in the frontend and displays the authenticated profile.
5. A tourist or local guide can open provider onboarding; the form calls `/api/v1/providers/onboard` and the backend creates or completes a pending provider profile without granting administrator permissions.
6. The frontend calls `/api/v1/providers/me` to determine whether onboarding already exists.

## Folder structure

```text
backend/
  app/
    main.py                 FastAPI app, CORS, health/admin-health routes
    config.py               environment-backed settings
    database.py             SQLAlchemy engine/session/base
    models.py               User, Provider, RefreshToken and enums
    api/v1/endpoints/
      auth.py               signup, login, refresh, logout, current-user
      providers.py          provider onboarding and current provider profile
      bookings.py           empty placeholder
      guides.py             empty placeholder
    schemas/providers.py    provider request/response schemas
  alembic/versions/         two tracked migrations
  tests/                    backend API tests
frontend/
  src/App.tsx               landing page and pathname-based page selection
  src/lib/api.ts            Axios client, token handling, provider API helpers
  src/lib/api/auth.ts       auth API helpers and TypeScript payloads
  src/lib/auth.tsx          authentication context and session lifecycle
  src/components/auth/      auth modal, forms, role selection, route guard
  src/routes/               landing-linked account, auth, and provider pages
  vite.config.ts            Vite server and `/api` proxy
docs/development.md         development and branch workflow
scripts/setup.sh            local environment/dependency/migration setup
requirements.txt            backend dependencies
```

## Important files

- `backend/app/main.py`: application assembly and currently hard-coded admin health credentials.
- `backend/app/api/v1/endpoints/auth.py`: core authentication implementation and reusable auth dependencies.
- `backend/app/models.py`: database model source of truth at runtime.
- `backend/alembic/versions/`: database migration history; compare it with the models before changing persistence.
- `frontend/src/lib/auth.tsx`: client session bootstrap and token lifecycle.
- `frontend/src/lib/api.ts`: Axios base URL, credentials, refresh retry, and provider requests.
- `frontend/src/App.tsx`: current routing and landing page composition.
- `frontend/src/routes/provider/Onboarding.tsx`: connected provider onboarding form.

## How to run

From the repository root, the documented setup is `bash scripts/setup.sh`. It creates/reuses `.venv`, installs backend dependencies, installs frontend dependencies, and runs Alembic migrations. Start the backend from `backend/` with `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`. Start the frontend from `frontend/` with `npm run dev -- --host 0.0.0.0 --port 5173`.

Backend checks are documented as `pytest -q` and `ruff check .` from `backend/`. Frontend checks are `npm run lint` and `npm run build` from `frontend/`. Test/build execution was not performed during this audit because it can mutate the existing SQLite database or generated frontend output; permission is pending.

## Conventions and design system

Python uses typed functions, SQLAlchemy declarative models, FastAPI dependency injection, Pydantic request/response models, and single-quoted strings. TypeScript uses functional React components, hooks, explicit TypeScript types, Axios helpers, and semicolon-free formatting. Frontend styling is component/page CSS with shared variables and a visual language based on deep navy, blue/ice accents, warm neutrals, rounded cards, strong section labels, and Nepal travel imagery. There is no component library or full client-side router.

## Security and configuration notes

Environment files are ignored and were not read. The settings module contains development fallback secrets, and `main.py` contains hard-coded `admin`/`admin` credentials; both require replacement or removal before any production deployment. Refresh cookies are currently configured with `secure=False`, which is appropriate only for local HTTP development.
