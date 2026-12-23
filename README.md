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