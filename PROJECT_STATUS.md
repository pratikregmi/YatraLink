# YatraLink Project Status

Audit basis: tracked source and configuration visible in the workspace on 2026-11-04. Runtime tests and production builds were not run because they may write to the existing SQLite database or generated frontend output. Git status could not be obtained: the local macOS environment reports that Xcode Command Line Tools are unavailable when invoking Git.

## Completed or substantially implemented

- FastAPI application setup, CORS, `/api/v1` version prefix, and health endpoint.
- Tourist and local-guide signup and login endpoints.
- Email validation, password policy validation, password confirmation, bcrypt hashing, duplicate-email handling, and response models that omit password hashes.
- JWT access tokens and refresh tokens; refresh-token hashes are persisted and logout revokes the stored token.
- Authenticated `/api/v1/auth/me` endpoint and role dependency helper.
- React authentication context, session storage for access tokens, refresh-cookie bootstrap, Axios bearer injection, 401 refresh retry, logout, and protected account route.
- Landing page, login/signup pages, role selection, account page, responsive auth UI, and provider onboarding UI.
- Provider onboarding API and model: category, bio, experience, daily rate, explicit pending/approved/rejected/suspended status, current provider profile, and duplicate-profile protection without granting administrator permissions.
- Alembic migrations for the initial users table and provider profiles.
- Backend auth/provider/health tests are present; frontend has testing dependencies but no frontend test files were found.
- CI configuration exists for backend tests/lint and frontend lint/build.

## Partially implemented or disconnected

- Marketplace discovery is represented in landing-page copy and a non-functional search input, but there is no guide/provider listing API, search query, filtering, availability, ratings, or frontend results page.
- Provider onboarding is connected end-to-end, but there is no provider profile editing, public profile, verification workflow, availability management, or provider dashboard.
- `bookings.py` and `guides.py` exist but are empty and are not included by the API router.
- Account and authentication are connected, but the frontend does not appear to provide a complete role-specific provider account/dashboard experience.
- The product documentation describes payments, messaging, reviews, maps, support, admin operations, and AI features, but no implementation was found for them.
- Refresh support exists in backend and frontend helpers, but there is no dedicated frontend test coverage for session expiry, refresh failure, or concurrent requests.

## Missing features

- Public guide/provider discovery and detail pages.
- Search, destination/category filtering, sorting, availability, and trust/verification data.
- Booking domain model, API, UI, lifecycle, and authorization rules.
- Payments, refunds, commissions, messaging, notifications, reviews, disputes, and support.
- Provider dashboard, earnings, availability, documents, and verification administration.
- Admin authentication/authorization beyond the development-only hard-coded health check.
- Frontend automated tests and backend database-isolated fixtures.

## Known bugs and risks

1. `RefreshToken` is defined in `backend/app/models.py`, but neither tracked migration creates `refresh_tokens`. Startup `Base.metadata.create_all()` can hide this mismatch on a fresh SQLite database, while migration-only environments can fail when login inserts a refresh token.
2. `HealthCheck` is also a model without a corresponding migration and is not used by the health route.
3. `Base.metadata.create_all()` runs during application import, mixing schema creation with Alembic migrations and making tests depend on a shared database state.
4. The admin health route uses hard-coded `admin`/`admin` credentials.
5. Development secret fallbacks are present in configuration; production deployments must require explicit secrets.
6. The frontend uses custom pathname routing without a `popstate` listener, so browser back/forward navigation may not update React state.
7. The final landing-page “Start exploring” button and several footer/social links are placeholders; the hero search control has no behavior.
8. The repository contains a generated-looking `frontend/dist` tree in the accessible workspace even though `dist/` is ignored; its provenance should be checked once Git is available.

## Areas requiring verification

- Backend test pass/fail state and whether tests contaminate `backend/yatraone.db`.
- Fresh-database behavior using only `alembic upgrade head`, especially refresh-token login.
- Frontend lint, TypeScript build, and actual browser behavior for auth refresh, navigation, and onboarding.
- CI reproducibility with the current dependency lockfiles and Python/Node versions.
- CORS, cookie security, secret management, and admin authorization before deployment.
- Whether existing local Git changes are present; Git status could not be read due missing macOS developer tools.
