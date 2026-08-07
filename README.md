# Service Platform Backend

Modular FastAPI backend for authentication, users, organizations, audit trails,
notifications, refresh tokens, and organization-level configuration.

## Stack

- Python
- FastAPI
- SQLAlchemy
- Alembic
- PostgreSQL
- JWT authentication
- Pytest
- Docker

## Features

- User registration, login, email verification, and password reset flows.
- JWT access tokens and refresh token persistence.
- Organization and organization-user management.
- Audit middleware for request/activity tracking.
- Notification module with email templates and delivery services.
- Public route allowlist and authentication middleware.
- Alembic migrations and automated test coverage.

## Local Setup

Create an environment file from `.env.example`, then start the stack:

```bash
docker compose up --build
```

Run tests:

```bash
pytest
```

## Notes

This repository does not include real secrets. Use `.env.example` as a template for
local development values.
