
# CareerPilot AI

A personal job discovery and application preparation platform built with Python, FastAPI, PostgreSQL and n8n. It includes job matching, deterministic DOCX application documents and candidate-controlled approval.

## Technology Stack

- Backend: Python, FastAPI
- Frontend: React, TypeScript and Vite
- Database: PostgreSQL 17
- Workflow automation: n8n
- Containerisation: Docker and Docker Compose
- Testing: Pytest and GitHub Actions

## Project Structure

```text
careerpilot-ai/
├── backend/
│   ├── app/
│   └── tests/
├── database/
│   └── init/
├── documents/
│   ├── base_cv/
│   └── generated/
├── n8n/
│   └── workflows/
├── scripts/
│   └── backup_database.sh
├── docs/
│   └── backup-and-recovery.md
├── backups/
├── docker-compose.yml
└── README.md
```

## Prerequisites

- Docker Engine
- Docker Compose plugin
- Git

## Local Setup

Clone the repository:

```bash
git clone https://github.com/mbengiivy/careerpilot-ai.git
cd careerpilot-ai
```

Configure environment variables:

```bash
cp .env.example .env
```

Edit `.env` and supply the required credentials and secrets. No external AI API key is required for the current template-based document generation. Never commit `.env` to Git.

Start the application:

```bash
docker compose up -d --build
```

Check service status:

```bash
docker compose ps
```

## Local Services

| Service | Address |
|---|---|
| FastAPI | http://localhost:8000 |
| FastAPI Swagger documentation | http://localhost:8000/docs |
| Backend readiness | http://localhost:8000/health/ready |
| Backend liveness | http://localhost:8000/health/live |
| n8n | http://localhost:5678 |
| PostgreSQL | localhost:5432 |

## Useful Docker Commands

Start services:

```bash
docker compose up -d
```

Rebuild and start:

```bash
docker compose up -d --build
```

View status:

```bash
docker compose ps
```

View logs:

```bash
docker compose logs -f
```

Stop services without deleting persistent volumes:

```bash
docker compose down
```

Avoid `docker compose down -v` unless you intentionally want to delete persistent volumes.

## Daily n8n Discovery Automation

The backend supports a dedicated machine credential for the existing n8n discovery workflow. Configure `AUTOMATION_API_TOKEN` (at least 32 characters) and `AUTOMATION_CANDIDATE_ID` in the local `.env`; generate a token with `openssl rand -hex 32`. Store the same token in an n8n Header Auth credential using header name `X-CareerPilot-Automation-Key`. The credential is restricted to discovery and matching endpoints for the configured candidate and cannot access candidate, application, document, or administrative endpoints. Do not put the token in workflow URLs or export it into Git.

The workflow should call `POST /discovery/run?candidate_id=2`, then `POST /matches/2` when the configured candidate profile is 2. Keep the candidate ID consistent with `AUTOMATION_CANDIDATE_ID`.

## Application Documents and Approval

CareerPilot currently generates DOCX application documents using deterministic templates and the candidate's stored profile and vacancy details. It does not call an external AI provider and does not require an AI API key. Generated documents must be reviewed by the candidate before requesting approval.

The candidate uses one account to manage their profile, prepare applications, and approve or reject their own pending applications. CareerPilot does not submit applications to employers automatically; the candidate opens the employer's application page and records submission manually.

## Testing

Run backend tests:

```bash
PYTHONPATH=backend python -m pytest -q backend/tests
```

GitHub Actions runs automated tests on pushes and pull requests targeting the main branch.

## Database Backup and Recovery

Create a validated PostgreSQL backup:

```bash
./scripts/backup_database.sh
```

List backups:

```bash
ls -lh backups/
```

Read the [Backup and Recovery Guide](docs/backup-and-recovery.md).

Note: n8n data is persisted separately in its Docker volume. A PostgreSQL backup does not include n8n workflows or credentials.

## Security Notes

- Keep `.env` out of version control.
- Use strong, unique secrets.
- Do not expose PostgreSQL publicly unless required and secured.
- Protect generated CVs, documents and database backups.
- Use HTTPS and appropriate access controls before public deployment.

## Current Deployment

CareerPilot AI currently runs locally using Docker Compose. Public hosting and production deployment are deferred.

## License

To be defined.
