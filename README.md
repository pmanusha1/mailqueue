# MailQueue

**Asynchronous Notification Delivery Infrastructure for Developers**

MailQueue is a centralized notification delivery platform that enables applications to submit, manage and monitor notifications through REST APIs.

The platform is designed to handle notification processing asynchronously, allowing applications to focus on their core business logic without managing delivery infrastructure.

> Project status: Under active development.

## Problem Statement

Applications that implement notification delivery independently often encounter challenges such as:

- Increased API response times due to synchronous delivery.
- Notification failures caused by temporary provider outages.
- Duplicate notifications during retries.
- Lack of centralized delivery tracking.
- Repeated implementation of notification infrastructure across applications.

MailQueue aims to address these challenges through a reusable, reliable and scalable notification delivery platform.

## Planned Features

### Application Management
- User authentication and session management
- Application registration and management
- API key generation, rotation and revocation
- Application-level data isolation

### Notification Management
- Email and webhook delivery
- Reusable notification templates
- Asynchronous background processing
- Scheduled and priority-based notifications

### Reliability
- Automatic retries with exponential backoff and jitter
- Idempotency and duplicate job prevention
- Transactional outbox pattern
- Dead-letter queue and failure recovery
- Distributed rate limiting

### Monitoring
- Notification lifecycle tracking
- Delivery attempt history
- Search, filtering and pagination
- Real-time status updates

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui |
| State Management | TanStack Query, Zustand |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Messaging | Redis, Celery |
| Authentication | JWT, Argon

## Current Implementation

### User Registration

- User registration REST API with FastAPI.
- PostgreSQL persistence using asynchronous SQLAlchemy.
- Version-controlled database migrations using Alembic.
- Secure password hashing using Argon2id.
- Pydantic request validation and input normalization.
- Repository and service layer architecture.
- Database-level duplicate email protection.
- Centralized exception handling and request ID tracking.
- React registration page with React Hook Form and Zod.
- Route-level lazy loading and production build optimization.

### Testing and Code Quality

- Password hashing and schema validation unit tests.
- Registration API integration tests.
- Concurrent duplicate registration testing.
- Database persistence and password confidentiality verification.
- Isolated PostgreSQL test database.
- Pytest coverage reporting.
- Ruff linting and formatting.
- ESLint and TypeScript build validation.

## Running Backend Tests

```bash
cd backend
source .venv/bin/activate
pip install -r requirements-dev.txt

pytest -v
```

### Code Coverage

```bash
pytest --cov=app --cov-branch --cov-report=term-missing
```

Integration tests require a running PostgreSQL
instance and a dedicated, migrated mailqueue_test
database configured through TEST_DATABASE_URL.