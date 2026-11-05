# YatraLink Development Roadmap

## Phase 0 — Stabilize the foundation

1. Make Alembic the single schema lifecycle: add migrations for `refresh_tokens` and any intended health table, then remove or isolate import-time `create_all`.
2. Make tests database-isolated and deterministic with a temporary/test database and explicit dependency overrides.
3. Replace development-only admin credentials and fallback secrets with required environment configuration and secure cookie settings for deployed environments.
4. Run backend tests/lint and frontend lint/build; resolve any environment or CI differences.

## Phase 1 — Provider discovery

1. Define the public provider/guide read model and API contract.
2. Implement provider listing, detail, category, destination, rate, and experience filters.
3. Connect the landing search and service cards to a real results page.
4. Add API and frontend tests for empty results, validation, authorization boundaries, and provider visibility.

## Phase 2 — Booking foundation

1. Define booking states, dates, participants, pricing snapshot, user/provider ownership, and cancellation rules.
2. Add booking migrations, schemas, endpoints, and authorization.
3. Add traveler booking flow and provider booking-management UI.
4. Add integration tests for creation, conflicts, state transitions, and unauthorized access.

## Phase 3 — Trust and communication

1. Add provider verification records and admin review workflow.
2. Add reviews tied to completed bookings.
3. Add messaging/notifications around booking lifecycle and support/dispute records.

## Phase 4 — Payments and operations

1. Select a payment provider and model payment intents, commissions, refunds, and reconciliation.
2. Implement provider earnings and admin operations.
3. Add observability, audit logging, rate limiting, and production deployment controls.

## Task dependencies and priority

The dependency order is:

```text
Migration/test foundation
          ↓
Provider discovery
          ↓
Booking lifecycle
          ↓
Verification + reviews + messaging
          ↓
Payments + admin operations
```

Discovery should precede bookings because the current product has no real provider inventory to select. Bookings should precede reviews, payments reconciliation, and most messaging because those features need a booking identity and lifecycle.

## Recommended next task

The single most important next task is **stabilize database migrations and test isolation**. Authentication and provider onboarding are the only meaningful backend workflows, and both depend on persistence. The current import-time `create_all()` masks that the refresh-token table is absent from Alembic history; this can make local behavior differ from CI or a migration-only deployment.

Likely files: `backend/app/main.py`, `backend/app/database.py`, `backend/app/models.py`, `backend/app/api/v1/endpoints/auth.py`, `backend/alembic/versions/`, `backend/tests/test_auth.py`, and test configuration. The deliverable should be a migration-complete schema, an explicit test database setup, and a clean startup path that does not create production tables as an import side effect.

The main risks are SQLite/PostgreSQL differences, migration behavior on existing users, test data leakage, and changing startup assumptions used by local development. Test it by creating a fresh database, running only `alembic upgrade head`, exercising signup/login/refresh/logout/provider onboarding, running the complete backend suite against an isolated database, and running Ruff/CI-equivalent checks. After this foundation is reliable, implement provider discovery as the next user-visible feature.
