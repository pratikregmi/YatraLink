# YatraLink (YatraOne)

YatraOne is a Nepal tourism marketplace that connects travelers with local
guides, sherpas, trekking guides, porters and drivers.

The first half of this README describes the code as it is today. The
"Product vision" section further down describes plans; anything there that is
not listed under "What is built" is not implemented yet.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, axios, oxlint |
| Backend | Python 3.13, FastAPI, SQLAlchemy 2, Pydantic v2, pydantic-settings |
| Database | SQLite in development (via `DATABASE_URL`; Postgres-ready, `psycopg` installed) |
| Migrations | Alembic |
| Auth | Argon2 password hashing, PyJWT access tokens, rotating refresh tokens in an httpOnly cookie, CSRF double-submit cookie |
| Tests and CI | pytest, ruff, GitHub Actions |

## Repository structure

```
backend/
  app/
    api/v1/endpoints/       HTTP routes (auth, providers, bookings, admin)
    application/services/   business logic
    infrastructure/         repositories, JWT, password hashing, CSRF, mailer
    schemas/                Pydantic request and response models
    models.py               SQLAlchemy models
    config.py               env-driven settings
    commands/               admin bootstrap and password reset scripts
  alembic/versions/         database migrations
  tests/
frontend/
  src/
    components/auth/        auth modal and protected route
    routes/                 account, login, signup, provider onboarding pages
    lib/                    axios client and auth context
docs/                       development notes
.github/workflows/          CI
```

## What is built

- Tourist and local-guide signup and login, email/password
- Access and refresh tokens with rotation, refresh-token reuse detection, logout
- Optional email verification and password reset (one-use, hashed tokens; console mailer in dev)
- Provider onboarding, provider profile, availability calendar (blocked days)
- Provider discovery with filters (category, language, region, price)
- Provider verification submissions reviewed by admins; trust level is derived
  only from approved verification records
- Booking requests with a status workflow (requested, accepted, declined,
  cancelled, completed) and overlap protection on accept
- Reviews on completed bookings, with admin hiding
- Admin: user management, provider approval, audit log
- Frontend: landing page, auth flows, account page, provider onboarding

Not built yet: payments, messaging, maps and location search, transport,
trekking and experience listings, dashboards, AI features.

## Local development

### Backend

```bash
python3 -m venv venv                 # once, at the repo root
source venv/bin/activate
pip install -r requirements.txt
cd backend
cp .env.example .env                 # then set your own values
alembic upgrade head
uvicorn app.main:app --reload --port 8010
```

API: `http://127.0.0.1:8010`. Interactive docs: `http://127.0.0.1:8010/docs`.

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5180`. The Vite dev server proxies `/api` to
`http://127.0.0.1:8010`. Keep `VITE_API_BASE_URL=/api/v1` in `frontend/.env`;
set `VITE_PROXY_TARGET` to point the proxy at another backend.

### Codespaces

`.devcontainer/setup.sh` creates the virtualenv, installs Python and frontend
dependencies and copies the environment templates when the Codespace starts.

## Environment variables

Backend (`backend/.env`, see `backend/.env.example`):

| Variable | Purpose |
|---|---|
| `APP_ENV` | `development` or `production`. Production refuses default secrets. |
| `DATABASE_URL` | SQLAlchemy URL. Default `sqlite:///./yatraone.db`. |
| `BACKEND_CORS_ORIGINS` | Allowed frontend origins (JSON list or comma-separated). |
| `JWT_ACCESS_TOKEN_SECRET_KEY`, `JWT_REFRESH_TOKEN_SECRET_KEY` | Signing secrets, at least 32 characters in production. |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | Token lifetimes. |
| `REFRESH_COOKIE_SECURE` | Must be `true` in production. |
| `EMAIL_VERIFICATION_REQUIRED` | Require verified email before login. |

Frontend: `VITE_API_BASE_URL` (optional, default `/api/v1`).

Never commit `.env` files. Only `.env.example` files are tracked.

## Health check

`GET /api/v1/health` returns `{"status": "ok", "service": "yatraone-api"}`.

## Verification

Run before every commit:

```bash
cd backend && python -m pytest -q && ruff check . && alembic check
cd frontend && npm run lint && npm run build
```

---

## Product vision

The rest of this document describes the planned product. It is not a list of
current features.

🚘 Private Cars
🚙 SUVs
🚐 Vans
🛻 Jeeps / 4x4
👨‍✈️ Drivers
🗺️ Multi-day Vehicle Hire

Travelers should be able to view:

Vehicle information
Provider information
Pricing
Availability
Capacity
Ratings
Verification information

and book directly through the platform.

🛡️ Trust & Verification

Trust is a core part of the YatraOne product.

The platform is designed around structured provider verification rather than simply displaying a generic "verified" label.

Potential verification layers include:

Identity Verification

Confirming the identity of the provider.

Certificate Verification

Checking relevant certificates or qualifications where applicable.

Phone Verification

Confirming provider contact information.

Profile Verification

Checking profile information.

Experience Verification

Reviewing experience-related information.

Customer Reviews

Building reputation through completed bookings and customer feedback.

Safety & Dispute Management

Supporting complaint resolution and safety policies.

Provider trust indicators may include:

✓ Identity Verified
✓ Certificate Verified
✓ Experienced Provider
★ Highly Rated

Important: Verification badges represent only information that has actually been checked. YatraOne should never imply that every provider or every claim is fully verified.

🔐 Privacy by Design

YatraOne does not position itself as a continuous tourist-tracking platform.

Location-based services operate with user consent.

For example:

Location Permission
        ↓
Find Nearby Services
        ↓
User Selects Provider
        ↓
Booking
        ↓
Optional Relevant Location Sharing

Users should control whether location access is granted.

During an active booking, relevant trip or location information may optionally be shared with the booked provider when required for coordination or safety.

Privacy, security, and data protection are foundational product principles.

📱 Product Ecosystem

YatraOne is designed as a multi-sided platform.

1. Tourist App

Travelers can:

Search
Discover
Compare
Book
Pay
Message providers
Manage trips
Review services
Request support
2. Service Provider App

Providers can:

Register
Complete verification
Build profiles
Manage availability
Receive booking requests
Communicate with customers
Navigate to customers
Manage earnings
View reviews
3. Partner Portal

Designed for:

Hotels
Transport companies
Trekking companies
Tourism businesses
Other tourism partners

Partners can potentially:

Manage services
Manage bookings
Manage staff
Manage availability
View analytics
Track earnings
4. Admin Platform

The YatraOne operations platform can support:

Provider verification
User management
Booking management
Payments
Refunds
Disputes
Customer support
Fraud monitoring
Analytics
Platform operations
🔄 How YatraOne Works
        DISCOVER
            ↓
     Compare Providers
            ↓
          BOOK
            ↓
      PAY & CONFIRM
            ↓
        CONNECT
            ↓
       EXPERIENCE
            ↓
         REVIEW
01 — Discover

Find relevant guides, trekking professionals, transportation, or experiences.

02 — Compare

Compare based on language, price, experience, rating, distance, and availability.

03 — Book

Select the service and preferred schedule.

04 — Connect

Communicate with the provider through the platform.

05 — Experience

Complete the journey.

06 — Review

Share feedback and help build the provider reputation system.

🤖 AI Travel Assistant — Future

AI is planned as a future intelligence layer rather than an existing core feature.

A traveler could eventually say:

"I have three days in Kathmandu. I like culture and photography. Tomorrow I want to visit Bhaktapur and need an English-speaking guide and private vehicle."

The future YatraOne AI assistant could generate:

✓ Suggested itinerary
✓ Guide recommendations
✓ Vehicle recommendations
✓ Estimated cost
✓ Schedule
✓ Route
✓ Booking options

The long-term goal is for YatraOne to evolve from a marketplace into an intelligent travel companion for Nepal.

🚀 Tourism Super-App Vision

YatraOne starts with local tourism services but is designed for a much larger ecosystem.

                 ┌───────────────┐
                 │    TOURIST    │
                 └───────┬───────┘
                         │
                         ▼
                  ┌─────────────┐
                  │   YatraOne  │
                  └──────┬──────┘
                         │
       ┌─────────┬───────┼───────┬─────────┐
       ▼         ▼       ▼       ▼         ▼
    Guides   Trekking  Transport Experiences Hotels
       │         │       │       │         │
       └─────────┴───────┼───────┴─────────┘
                         │
                         ▼
                  AI Travel Layer
                         │
                         ▼
                 Complete Journey

Long-term ecosystem components may include:

Guides
Sherpas
Porters
Trekking services
Transportation
Experiences
Hotels
Activities
Payments
Messaging
Reviews
Travel assistance
AI trip planning
💰 Proposed Business Model

These are proposed revenue streams, not current revenue.

1. Booking Commission

Commission on completed marketplace bookings.

2. Transport Commission

Commission from transport bookings.

3. Premium Tourist Membership

Optional premium features for travelers.

4. Provider Subscriptions

Optional subscription plans for providers.

5. Featured Provider Placement

Promotional placement subject to fairness and trust policies.

6. B2B Partnerships

Partnership opportunities with hotels, tourism companies, and other organizations.

7. Curated Tourism Packages

Commission or margin from curated experiences and packages.

8. Future Travel Services

Additional revenue streams as the platform expands.

📊 Market Opportunity

YatraOne is initially focused on Nepal's international tourism market.

The market strategy should be supported by verified data.

[Insert verified Nepal international tourist arrival data]

[Insert verified tourism spending data]

[Insert TAM / SAM / SOM research]

[Insert verified tourism-services market opportunity]

No market numbers should be invented.

🗺️ Launch Strategy

YatraOne plans to expand in phases.

Phase 1 — Kathmandu

Initial focus areas:

Thamel
Basantapur
Swayambhunath
Pashupatinath
Boudhanath
Patan
Bhaktapur

Focus:

Guides + multilingual matching + nearby discovery + initial transport

Phase 2 — Major Tourism Hubs

Expand into:

Pokhara
Chitwan
Lumbini
Trekking gateways
Phase 3 — Trekking Ecosystem

Expand into major trekking regions including:

Annapurna
Everest-related tourism ecosystem
Other major trekking regions
Phase 4 — Nationwide Tourism Network

Expand across Nepal.

Potential services:

Guides
Transport
Experiences
Trekking
Accommodation
Activities
Travel Support
Phase 5 — International Expansion

Explore other tourism-heavy markets where a similar trusted local-services marketplace model can be applied.

🧠 Product Principles

YatraOne follows several core principles.

Trust First

Customers should understand who they are booking.

Local First

Empower local tourism professionals.

Transparent

Pricing, availability, provider information, and platform policies should be clear.

Privacy by Design

Location and user information should be controlled by the traveler.

Human + Technology

Technology should make local human expertise easier to discover.

Global Experience

The product should feel accessible to international travelers.

Scalable Architecture

The platform should be designed to expand beyond the initial use case.

🏗️ Technology Stack

See "Tech stack" and "Repository structure" at the top of this README. The
stack in use is React + TypeScript + Vite on the frontend and FastAPI +
SQLAlchemy + Alembic on the backend.

Possible future integrations: Mapbox or Google Maps, Google sign-in, a payment
provider.

🗃️ Core Data Model

The platform is designed around marketplace entities.

User
 │
 ├── Tourist
 │
 └── Provider
       │
       ├── Languages
       ├── Verification
       ├── Services
       ├── Vehicles
       └── Experiences

Tourist
   │
   └── Bookings
          │
          ├── Provider
          ├── Service
          ├── Payment
          └── Review

Core entities may include:

User
Provider
ProviderLanguage
Verification
Service
Booking
Review
Vehicle
Experience
Payment
Message
Availability
🔎 Marketplace Search

YatraOne should eventually support search and filtering by:

Category

Guide, Trekking, Transport, Experience, etc.

Location

City, destination, trekking region, or nearby location.

Distance

For location-based discovery.

Language

Search providers based on spoken language.

Price

Hourly, daily, or service price.

Rating

Provider reviews and ratings.

Experience

Years of relevant experience.

Availability

Available now, date-specific, or schedule-based.

Specialty

Cultural tourism, photography, trekking, food, history, etc.

🔐 Security & Privacy

Security should be considered from the beginning.

Important areas include:

Authentication
Authorization
Input validation
API security
Rate limiting
Secure sessions
Password hashing
Data protection
Payment security
Audit logs
Role-based access control
Admin permissions

Sensitive information must never be unnecessarily exposed.

🧪 Development Status

Early product development. See "What is built" at the top of this README for
the features that exist in code today.

Planned next: provider search UI, booking UI, provider dashboard, messaging,
payments, transport, trekking and experiences marketplaces, AI travel assistant.

⚠️ Project Disclaimer

YatraOne is an evolving startup concept and product under development.

Some features described in this README represent:

Planned functionality
Product concepts
Future capabilities
Proposed business models

They should not be interpreted as currently available functionality unless implemented in the application.

Market data, user numbers, revenue figures, partnerships, and traction should only be added when supported by verified evidence.

🌱 Long-Term Vision

The long-term goal is larger than guide booking.

YatraOne aims to become the trusted digital layer connecting travelers with Nepal's tourism ecosystem.

From:

Finding a Guide

to:

Planning the Journey
        ↓
Finding People
        ↓
Booking Services
        ↓
Arranging Transport
        ↓
Discovering Experiences
        ↓
Managing the Trip
        ↓
Getting Travel Assistance

Ultimately:

One platform for the entire Nepal travel journey.

🤝 Contributing

YatraOne is currently under active development.

Contributions, product feedback, technical suggestions, and ideas around tourism technology are welcome.

For significant changes:

Fork the repository.
Create a feature branch.
Make your changes.
Add or update tests where appropriate.
Run linting and type checks.
Commit your changes.
Open a pull request.

Example:

git checkout -b feature/nearby-guide-discovery
💻 Getting Started

See "Local development" and "Environment variables" at the top of this README.

🧑‍💻 Development Principles

When contributing to YatraOne:

Build reusable components.
Keep business logic separate from UI.
Validate user input.
Avoid unnecessary client-side rendering.
Keep pages responsive.
Optimize images.
Write meaningful commit messages.
Test important user flows.
Never fabricate marketplace data.
Clearly distinguish demo data from real provider data.
Never expose private user information.
Never claim a provider is verified without actual verification.
📌 Roadmap
                 YATRAONE ROADMAP

          ┌───────────────────────────┐
          │       MVP FOUNDATION      │
          └─────────────┬─────────────┘
                        ↓
                Guide Marketplace
                        ↓
              Nearby Discovery
                        ↓
             Multilingual Matching
                        ↓
                   Booking
                        ↓
             Transport Marketplace
                        ↓
              Trekking Marketplace
                        ↓
              Experiences Marketplace
                        ↓
                 Provider Network
                        ↓
                Tourism Ecosystem
                        ↓
              AI Travel Assistant
                        ↓
                Nepal Super-App
                        ↓
              International Expansion
🌐 Vision
From local roots to a global footprint.

YatraOne believes Nepal's tourism industry can become easier to discover, easier to trust, and more digitally connected.

We are building technology that helps travelers connect with the people who make Nepal special.