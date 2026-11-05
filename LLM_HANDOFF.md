# YatraLink / YatraOne — LLM Handoff

Last updated: 2026-11-05

This document is the continuation brief for another software-engineering LLM. It records what has actually been inspected or implemented, what remains unfinished, and what must not be assumed.

## 1. Product context

YatraLink is the repository name. Older product documents and the investor deck use “YatraOne”. The product vision is a Nepal-focused tourism marketplace connecting international travelers with trusted local people and travel-service providers.

The investor deck is [YatraOne_Investor_Deck.pptx](./YatraOne_Investor_Deck.pptx). Its product direction is:

- Phase-one guide marketplace in Kathmandu.
- Local and multilingual guides.
- Sherpas, trekking guides, and porters.
- Transport providers and private vehicles.
- Discovery, comparison, booking, communication, payment, and reviews.
- Trust layers such as identity, certificate, experience, rating, phone, and profile verification.
- Later expansion to hotels, restaurants, rentals, experiences, and other travel services.
- A future AI travel assistant; the deck explicitly says this does not exist today.

The deck contains placeholders for market-size, tourist-arrival, spend, commission, pricing, contact, and partnership data. Those figures must not be treated as verified traction or current business metrics.

## 2. Current technology

- Backend: Python, FastAPI, SQLAlchemy ORM, Pydantic, Alembic.
- Current local database: SQLite at `backend/yatraone.db` by default.
- PostgreSQL driver: declared in [requirements.txt](./requirements.txt), but PostgreSQL is not currently the runtime default and no PostgreSQL deployment was verified.
- Frontend: React 19, TypeScript, Vite, Axios, plain CSS.
- Authentication: JWT access tokens, database-backed refresh-token records, HTTP-only refresh cookie, bearer authorization.
- Testing: pytest/FastAPI TestClient backend tests; frontend lint and build tooling. No frontend test files were found.

## 3. Work completed

### Authentication and identity

Implemented or substantially implemented:

- Tourist signup: `POST /api/v1/auth/tourist/signup`.
- Local-guide signup: `POST /api/v1/auth/guide/signup`.
- Generic login: `POST /api/v1/auth/login`.
- Tourist login: `POST /api/v1/auth/tourist/login`.
- Guide login: `POST /api/v1/auth/guide/login`.
- Refresh: `POST /api/v1/auth/refresh`.
- Logout: `POST /api/v1/auth/logout`.
- Current user: `GET /api/v1/auth/me`.
- Password confirmation and password-strength validation.
- Email normalization and duplicate-email rejection.
- Public registration never accepts ADMIN as a role.
- Guide signup requires a service category.
- New accounts are automatically marked email-verified while `EMAIL_VERIFICATION_REQUIRED=false`.
- Inactive users are now rejected during login.
- Generic login was changed so an existing admin can log in; public signup remains restricted.

### JWT and session behavior

- Access tokens default to 15 minutes.
- Refresh tokens default to 30 days.
- Access JWTs include subject, token type, issued-at, expiry, issuer, audience, and JTI.
- Refresh tokens are stored as hashes in the database.
- Refresh-token rotation and replacement tracking exist.
- Reuse of a rotated refresh token revokes the user’s active refresh tokens.
- Refresh tokens are sent through an HTTP-only cookie.
- CSRF cookie/header checking exists for cookie-based refresh/logout requests.
- Frontend stores the access token in `sessionStorage`, not localStorage.
- Axios adds bearer headers and coordinates refresh attempts through a shared promise.

### Roles and provider profiles

Current `UserRole` values in [models.py](./backend/app/models.py):

- `TOURIST`
- `LOCAL_GUIDE`
- `ADMIN`
- Legacy `PROVIDER` still exists in the enum for compatibility but should not be assigned to new users.

Provider categories include guide, sherpa, trekking guide, porter, and driver. Provider status includes pending, approved, rejected, and suspended.

Guide signup creates a pending provider profile. Provider category does not grant admin permissions. Provider onboarding does not change the central account role.

### Admin operations

Implemented in [admin.py](./backend/app/api/v1/endpoints/admin.py):

- List users.
- Create users as an authenticated admin.
- Activate or suspend users.
- Change user roles.
- Review provider status.
- List administrative audit logs.
- Prevent admins from suspending themselves.
- Prevent admins from removing their own admin role.
- Prevent assignment of the legacy `PROVIDER` role.

The first admin was created locally through [bootstrap_admin.py](./backend/app/commands/bootstrap_admin.py) using environment-provided credentials. The command is idempotent.

### Frontend

- React authentication context exists in [auth.tsx](./frontend/src/lib/auth.tsx).
- Axios configuration and bearer/refresh behavior exist in [api.ts](./frontend/src/lib/api.ts).
- Tourist and guide role selection exists in the auth modal.
- Login/signup pages exist.
- `/account` and provider onboarding are protected in the frontend.
- The frontend retrieves the current role from `/api/v1/auth/me`.
- Provider onboarding is connected to the backend.

### Database and migrations

Existing tracked migrations:

- `0001_create_users`
- `0002_add_provider_profiles`
- `0003_auth_security_foundation`
- `0004_reconcile_auth_security_schema`

The local database had existing tables but no migration revision marker. A verified backup was created at:

`backend/yatraone.db.backup-20261104-auth-migration`

The existing database was stamped at `0003_auth_security_foundation`, then upgraded to:

`0004_reconcile_auth_security_schema (head)`

The reconciliation migration adds only missing authentication/security columns to the partially upgraded local SQLite schema.

## 4. Important current files

- [backend/app/main.py](./backend/app/main.py): FastAPI application assembly and CORS.
- [backend/app/config.py](./backend/app/config.py): environment-backed settings; SQLite remains the default.
- [backend/app/database.py](./backend/app/database.py): SQLAlchemy engine and session factory.
- [backend/app/models.py](./backend/app/models.py): current ORM models and enums.
- [backend/app/api/v1/endpoints/auth.py](./backend/app/api/v1/endpoints/auth.py): authentication routes, JWT logic, password hashing, and auth dependencies.
- [backend/app/api/v1/endpoints/admin.py](./backend/app/api/v1/endpoints/admin.py): admin routes and currently mixed route/business/database logic.
- [backend/app/api/v1/endpoints/providers.py](./backend/app/api/v1/endpoints/providers.py): provider onboarding.
- [backend/app/api/v1/router.py](./backend/app/api/v1/router.py): API route registration.
- [backend/app/commands/bootstrap_admin.py](./backend/app/commands/bootstrap_admin.py): secure initial-admin bootstrap.
- [backend/alembic/env.py](./backend/alembic/env.py): Alembic environment configuration.
- [backend/alembic.ini](./backend/alembic.ini): currently contains a SQLite URL and should eventually be environment-driven.
- [frontend/src/lib/auth.tsx](./frontend/src/lib/auth.tsx): frontend session lifecycle.
- [frontend/src/lib/api.ts](./frontend/src/lib/api.ts): Axios API client and refresh behavior.
- [frontend/src/App.tsx](./frontend/src/App.tsx): lightweight pathname-based frontend routing.

## 5. Known problems and risks

### Architecture

The backend is not yet a true three-layer architecture. Endpoint modules currently mix HTTP concerns, Pydantic schemas, business rules, security logic, SQLAlchemy queries, and commits.

The requested target is a modular monolith with:

1. Presentation/API layer: FastAPI routes and request/response schemas.
2. Application/business layer: authentication, admin, provider, booking, and policy services.
3. Infrastructure/data layer: SQLAlchemy repositories, database sessions, JWT/password adapters, and external integrations.

Refactor incrementally. Preserve existing API paths while extracting services and repositories.

### Database

- SQLite is still the actual default database.
- PostgreSQL has not been connected or verified.
- PostGIS has not been added.
- Alembic configuration is still SQLite-oriented and should be made environment-driven before PostgreSQL work.
- Do not delete or recreate the local database without another backup and explicit approval.
- Remove import-time schema creation if present and make Alembic the only schema lifecycle.

### Security

- Development fallback JWT secrets still exist in configuration; production must require explicit secrets.
- Refresh cookie security is configured for local HTTP development and must use secure cookies in HTTPS deployment.
- There is no verified rate limiting, login lockout, password reset, email-verification delivery, or breach-password check.
- The bcrypt/Passlib combination produced a warning about `bcrypt.__about__.__version__` during admin bootstrap. It did not prevent account creation. Argon2 should become the explicit production hashing path after dependency/environment cleanup.
- Never expose passwords, JWTs, database URLs, or `.env` contents in a handoff or commit.

### Frontend

- Routing uses `window.history.pushState` and local pathname state; browser `popstate` handling needs verification.
- Admin frontend pages do not exist yet.
- Frontend auth behavior has not been verified in a real browser session after the latest backend/database changes.

### Unimplemented product features

- Public guide/provider discovery.
- Search and geographic filtering.
- Availability.
- Booking domain and booking lifecycle.
- Payments, refunds, commissions, and reconciliation.
- Reviews.
- Messaging and notifications.
- Provider verification workflow UI.
- Admin dashboard UI.
- Disputes, support, fraud monitoring, and analytics.
- AI travel assistant.

`backend/app/api/v1/endpoints/bookings.py` and `guides.py` are placeholders and are not functional marketplace modules.

## 6. Environment and operational notes

- The local shell environment had stale console-script shebangs pointing to an old project path. `venv/bin/uvicorn` and `venv/bin/alembic` were corrected, but recreating the virtual environment is the durable fix.
- Use `python3 -m alembic` and `python3 -m uvicorn` if console scripts show a bad-interpreter error.
- Port 8000 was already occupied by a FastAPI reload parent/child process during troubleshooting. Check before starting another server:

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

- Backend startup command:

```bash
cd backend
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Swagger URL: `http://localhost:8000/docs`.
- Admin login endpoint: `POST /api/v1/auth/login`.
- Swagger bearer value format: `Bearer <complete-access-token>`.

## 7. Verification status

Verified by inspection or commands:

- Local SQLite integrity check passed before migration.
- Database backup exists.
- Alembic head reached `0004_reconcile_auth_security_schema`.
- Admin bootstrap printed `Administrator created.`
- Editor diagnostics reported no errors for the changed authentication/admin/migration files.

Not verified:

- Full backend pytest suite.
- Full backend lint suite.
- PostgreSQL runtime.
- Real browser login/signup/refresh/logout flow after migration.
- Production configuration.
- Git status; local Git commands were unavailable because macOS developer tools were missing in the agent environment.

Do not claim the full project is tested or production-ready.

## 8. Recommended continuation order

### Phase A — Stabilize and verify the current foundation

1. Run the backend with the repaired environment.
2. Verify admin login, `/auth/me`, admin health, user creation, role changes, suspend/reactivate, provider review, refresh, and logout.
3. Run backend tests against an isolated test database.
4. Remove development fallback secrets and hard-coded development credentials.
5. Resolve Argon2/bcrypt dependency selection and warning.

### Phase B — Three-layer architecture refactor

1. Extract security adapters into `infrastructure/security/`.
2. Add user, token, provider, and audit repositories.
3. Add `AuthService`, `AdminService`, and `ProviderService`.
4. Move business decisions and transactions out of endpoint modules.
5. Keep the existing API contracts unchanged.
6. Add service-level tests and API integration tests.

### Phase C — PostgreSQL/PostGIS foundation

1. Make `DATABASE_URL` drive both SQLAlchemy and Alembic.
2. Provision a separate PostgreSQL database.
3. Enable PostGIS only when geographic requirements are implemented.
4. Create a verified backup and migration plan for SQLite data.
5. Validate row counts, unique constraints, foreign keys, roles, refresh sessions, and timestamps.
6. Keep SQLite available for isolated local tests only if behavior remains compatible.

### Phase D — Provider discovery

Implement provider listing, detail pages, categories, languages, regions, pricing, ratings, availability, and trust labels before booking.

### Phase E — Booking and marketplace operations

Implement booking states, pricing snapshots, ownership rules, cancellations, payments, reviews, messaging, support, and admin operations in dependency order.

## 9. Immediate next task

The next task should be a verified authentication test pass followed by the three-layer authentication refactor. Do not start marketplace features until authentication, migrations, test isolation, and authorization boundaries are stable.

The first refactor target is [backend/app/api/v1/endpoints/auth.py](./backend/app/api/v1/endpoints/auth.py), followed by [backend/app/api/v1/endpoints/admin.py](./backend/app/api/v1/endpoints/admin.py). Preserve every current route while moving business and persistence responsibilities behind services and repositories.
