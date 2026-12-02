
# CareerPilot AI — Backup and Recovery

## 1. Overview

CareerPilot AI uses PostgreSQL for application data and a separate Docker volume for n8n workflows and configuration.

PostgreSQL backups are stored in the local `backups/` directory. These files are excluded from Git.

## 2. Create a database backup

From the project root, run:

```bash
./scripts/backup_database.sh
```

The script:
- Checks PostgreSQL availability.
- Creates a custom-format database dump.
- Validates the backup archive.
- Applies restrictive file permissions.
- Stores the backup in `backups/`.

## 3. List existing backups

```bash
ls -lh backups/
```

Keep important backups somewhere outside the project directory and preferably outside your computer.

## 4. Restore into a separate database

Do not restore over the live database unless you have deliberately planned the recovery.

Create a temporary recovery database:

```bash
docker compose exec -T postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" createdb -h 127.0.0.1 -U "$POSTGRES_USER" careerpilot_recovery'
```

Restore a selected backup. Replace the filename with the actual backup filename:

```bash
docker compose exec -T postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" pg_restore --exit-on-error --no-owner -h 127.0.0.1 -U "$POSTGRES_USER" -d careerpilot_recovery' < backups/careerpilot_YYYYMMDD_HHMMSS.dump
```

Check the restored tables:

```bash
docker compose exec -T postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" psql -h 127.0.0.1 -U "$POSTGRES_USER" -d careerpilot_recovery -c "\dt"'
```

After verification, remove the temporary database:

```bash
docker compose exec -T postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" dropdb -h 127.0.0.1 -U "$POSTGRES_USER" --if-exists careerpilot_recovery'
```

## 5. n8n persistence

n8n data is stored separately in the Docker volume:

`careerpilot-ai_n8n_data`

The PostgreSQL backup does not include n8n workflows or credentials.

Normal shutdown preserves named volumes:

```bash
docker compose down
```

Avoid:

```bash
docker compose down -v
```

The `-v` option removes named volumes and can permanently delete database and n8n data.

## 6. Operational checks

Check service status:

```bash
docker compose ps
```

Check backend readiness:

```bash
curl -f http://localhost:8000/health/ready
```

Inspect service logs:

```bash
docker compose logs --tail=100 backend
docker compose logs --tail=100 postgres
docker compose logs --tail=100 n8n
```

## 7. Backup limitations

- PostgreSQL dumps do not include n8n volume data.
- Local backups may be lost if your computer or storage fails.
- Store important backups on separate secure storage.
- Protect backups because they may contain sensitive application data.
- Test restoration periodically.

## 8. Recovery considerations

The restore procedure creates a separate database for verification. It does not automatically switch the running application to that database.

A full recovery also requires configuring the application to use the recovered database and verifying its operation.
