# PostgreSQL Minor-Version Upgrade

Documentation and practical procedures for performing PostgreSQL minor-version upgrades safely.

## Available Runbooks

### PostgreSQL 17.11 → 17.12

| Item | Details |
|---|---|
| Platform | CentOS Stream 9 |
| Installation method | PostgreSQL Global Development Group (PGDG) RPM packages |
| Upgrade type | Minor-version upgrade |

[**View PostgreSQL 17.11 → 17.12 Upgrade Runbook**](postgresql-17.11-to-17.12.md)

## What This Runbook Covers

- Pre-upgrade health checks and preparation
- Database, configuration, and systemd override backups
- Logical replication validation
- PostgreSQL release-note review
- B-tree index compatibility checks and maintenance
- PostgreSQL package upgrade and service restart
- Post-upgrade database and replication validation
- Rollback planning and considerations

## Upgrade Outcome

**Successfully upgraded PostgreSQL from 17.11 to 17.12.**

Post-upgrade validation confirmed that the PostgreSQL service started successfully, databases were accessible, and logical replication resumed streaming.
