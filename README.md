# Service Platform Backend

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Pytest](https://img.shields.io/badge/Tests-Pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)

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

## Architecture

```mermaid
flowchart TD
    C[Web and mobile clients] --> A[FastAPI API]
    A --> M[Domain modules]
    M --> D[SQLAlchemy + Alembic]
    D --> P[(PostgreSQL)]
    A --> N[Email notifications]
```

The project follows a modular structure that separates API routes, business logic,
persistence, authentication, notifications, and cross-cutting concerns such as audit
and rate limiting.

## Local setup

Create an environment file from `.env.example`, then start the stack:

```bash
docker compose up --build
```

The container applies database migrations on startup. Without Docker, run
`alembic upgrade head` before starting the API or the tests.

Run tests:

```bash
pytest
```

## Related project

- [SightSocial Accessibility Frontend](https://github.com/D4rkevi1/sight-social-accessibility-frontend) — accessible Next.js client connected to this backend.

## Security

This repository does not include real secrets. Use `.env.example` as a template for
local development values.
