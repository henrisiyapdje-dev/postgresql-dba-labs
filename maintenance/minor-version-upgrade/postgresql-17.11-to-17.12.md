# PostgreSQL 17.11 to 17.12 Minor Version Upgrade

## 1. Overview

| Item | Details |
|---|---|
| Project | PostgreSQL DBA Lab |
| Upgrade type | Minor version upgrade |
| Previous version | PostgreSQL 17.11 |
| Target version | PostgreSQL 17.12 |
| Operating system | CentOS Stream 9 |
| Installation method | PGDG RPM packages |
| PostgreSQL service | `postgresql-17.service` |
| Data directory | `/opt/pgsql/data` |
| PostgreSQL port | `5432` |
| Upgrade date | December 9, 2026 |
| Result | Successful |

### Objective

Perform a controlled PostgreSQL minor-version upgrade from 17.11 to 17.12 while preserving the existing database cluster, configuration, and logical replication setup.

The procedure includes pre-upgrade checks, backup preparation, package installation, post-upgrade validation, and index maintenance.

### Scope

This procedure applies to a PostgreSQL 17 minor-version upgrade on a PGDG RPM-based installation.

A minor-version upgrade does not require `pg_upgrade` or a database dump/restore migration. The existing data directory is retained. However, backups are still required for recovery planning.

---

## 2. Environment and database inventory

### Server configuration

- Host: `suta-dev-pg-vm`

- PostgreSQL binaries: `/usr/pgsql-17/bin/`

- Data directory: `/opt/pgsql/data`

- Configuration files: `/opt/pgsql/data/`

- Backup directory: `/pgBACKUP/patching_17_12/`

### Database inventory

The following databases were present before the upgrade:

| Database | Status |
|---|---|
| postgres | Available |
| suta_access_restore | Available |
| suta_custom_restore | Available |
| suta_plain_restore | Available |
| suta_schema_restore | Available |
| suta_shop | Available |

All six databases were accessible after the upgrade.

---

## 3. Pre-upgrade preparation

### 3.1 Verify the current PostgreSQL version

```bash

/usr/pgsql-17/bin/postgres --version

/usr/pgsql-17/bin/psql --version

```

Expected version before upgrade:

```text

postgres (PostgreSQL) 17.11

psql (PostgreSQL) 17.11

```

### 3.2 Verify service health

```bash

sudo systemctl status postgresql-17

sudo systemctl is-active postgresql-17

```

Verify PostgreSQL accepts connections:

```bash

/usr/pgsql-17/bin/pg_isready \

   -h 127.0.0.1 \

   -p 5432

```

Expected result:

```text

127.0.0.1:5432 - accepting connections

```

### 3.3 Verify the systemd configuration

The PostgreSQL service uses a systemd override to specify the data directory.

```bash

sudo systemctl show postgresql-17 \

   -p ActiveState \

   -p SubState \

   -p Environment

```

Expected configuration includes:

```text

Environment=PGDATA=/opt/pgsql/data

```

Confirm the override file:

```bash

sudo cat \

   /etc/systemd/system/postgresql-17.service.d/override.conf

```

### 3.4 Check available package updates

```bash

sudo dnf check-update \

   postgresql17 \

   postgresql17-server \

   postgresql17-libs \

   postgresql17-contrib

```

The PGDG repository reported PostgreSQL 17.12 packages as available.

---

## 4. Backup procedure

### 4.1 Create the backup directory

```bash

sudo mkdir -p /pgBACKUP/patching_17_12

sudo chown postgres:postgres \

   /pgBACKUP/patching_17_12

sudo chmod 700 \

   /pgBACKUP/patching_17_12

```

### 4.2 Back up global objects

Run as the PostgreSQL operating-system account:

```bash

sudo -iu postgres


```

Create a global objects backup:

```bash

/usr/pgsql-17/bin/pg_dumpall \

   -p 5432 \

   -U postgres \

   --globals-only \

   > /pgBACKUP/patching_17_12/globals_17_11.sql

```

The global objects backup includes cluster-level objects such as roles and tablespaces.

**Security note:** This file can contain password verifiers and other sensitive configuration information. Restrict access.

### 4.3 Back up individual databases

Create custom-format backups:

```bash

for db in \

   postgres \

   suta_access_restore \

   suta_custom_restore \

   suta_plain_restore \

   suta_schema_restore \

   suta_shop

do

   /usr/pgsql-17/bin/pg_dump \

     -p 5432 \

     -U postgres \

     -Fc \

     -f "/pgBACKUP/patching_17_12/${db}_17_11.dump" \

     "$db"

done

```

### 4.4 Validate backup archive readability

```bash

for file in /pgBACKUP/patching_17_12/*.dump

do

   echo "Checking: $file"

   /usr/pgsql-17/bin/pg_restore --list "$file" >/dev/null \

     && echo "Archive readable"

done

```

All six database archives passed the `pg_restore --list` check.

**Important:** This validates that PostgreSQL can read the archive table of contents. It does not prove that a complete restore will succeed. A separate restore test is still required.

### 4.5 Back up PostgreSQL configuration

PostgreSQL configuration files and the systemd service override were copied to:

```text
/pgBACKUP/patching_17_12/config/
```

Files included:

- `postgresql.conf`
- `pg_hba.conf`
- `pg_ident.conf`
- `postgresql-17.service.d/override.conf`

The systemd override preserves the PostgreSQL data directory setting:

```ini
[Service]
Environment=PGDATA=/opt/pgsql/data
```

Restrict access to the backup files and directories:

```bash
sudo find /pgBACKUP/patching_17_12/config \
   -type d -exec chmod 700 {} +

sudo find /pgBACKUP/patching_17_12/config \
   -type f -exec chmod 600 {} +
```

### 4.6 Verify backup storage

```bash

df -h /pgBACKUP

du -sh /pgBACKUP/patching_17_12

ls -lh /pgBACKUP/patching_17_12

```

Observed backup footprint was approximately 30 MB.

---

## 5. Logical replication checks

The environment uses logical replication from the `suta_shop` database.

Before the upgrade, verify the publisher connection:

```sql

SELECT

     pid,

     usename,

     application_name,

     client_addr,

     state,

     sync_state,

     sent_lsn,

     write_lsn,

     flush_lsn,

     replay_lsn

FROM pg_stat_replication;

```

Verify the logical replication slot:

```sql

SELECT

     slot_name,

     slot_type,

     database,

     active,

     restart_lsn,

     confirmed_flush_lsn

FROM pg_replication_slots;

```

Observed pre-upgrade state:

- Slot: `employee_sub`

- Type: logical

- Database: `suta_shop`

- Active: true

- Replication state: streaming

- Subscriber address: `<subscriber_private_ip>`

The publication was named `employee_pub`.

**Operational precaution:** Do not drop or recreate the logical replication slot or publication as part of a routine minor-version upgrade. Verify that replication reconnects after PostgreSQL restarts.

---

## 6. PostgreSQL 17.12 release-note review

Before installing the update, review the official release notes:

https://www.postgresql.org/docs/17/release-17-12.html

Important findings:

- PostgreSQL 17.12 does not require a dump/restore when upgrading from another PostgreSQL 17 minor release.

- The release includes fixes involving B-tree index behavior.

- The release notes instruct administrators to examine changes mentioning `REINDEX` and rebuild indexes that may be affected.

- Users relying on incremental backups should take a new full backup after updating.

### B-tree index investigation

The lab included a test table using an unrestricted `bpchar` column.

Example:

```sql

CREATE SCHEMA patch_lab;

CREATE TABLE patch_lab.bpchar_unrestricted (

     id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

     employee_code pg_catalog.bpchar

);

INSERT INTO patch_lab.bpchar_unrestricted(employee_code)

VALUES

     ('EMP001'),

     ('EMP002'),

     ('EMP003'),

     ('EMP004');

CREATE INDEX idx_bpchar_unrestricted

ON patch_lab.bpchar_unrestricted

USING btree (employee_code);

```

An index inventory was performed across the six databases.

The investigation identified one matching index:

| Database | Schema | Table | Index |
|---|---|---|---|
| suta_shop | patch_lab | bpchar_unrestricted | idx_bpchar_unrestricted |

The bounded `CHAR(10)` test column was separately identified as a different type definition.

**Production note:** Use the exact release-note guidance and affected-index criteria when performing this audit in another environment. Do not assume that this lab's one-index result applies to every PostgreSQL installation.

---

## 7. Maintenance window and shutdown

### 7.1 Check active client sessions

Before stopping PostgreSQL, inspect current sessions:

```sql

SELECT

     datname,

     usename,

     application_name,

     client_addr,

     state,

     count(*) AS session_count

FROM pg_stat_activity

WHERE pid <> pg_backend_pid()

GROUP BY

     datname,

     usename,

     application_name,

     client_addr,

     state

ORDER BY datname;

```

Confirm that application connections have been drained or that the maintenance window has been communicated.

### 7.2 Stop PostgreSQL

Exit the SQL session and stop the service:

```bash

sudo systemctl stop postgresql-17

```

Verify:

```bash

sudo systemctl status postgresql-17

```

Expected state:

```text

inactive (dead)

```

The PostgreSQL server log was also reviewed. It recorded a fast shutdown request, transaction termination, a completed shutdown checkpoint, and:

```text

LOG: database system is shut down

```

Systemd also reported a child-process SIGKILL during shutdown, but PostgreSQL logged its final shutdown after the checkpoint completed.

---

## 8. Install PostgreSQL 17.12

With PostgreSQL stopped, install the updated packages:

```bash

sudo dnf upgrade \

   postgresql17 \

   postgresql17-server \

   postgresql17-libs \

   postgresql17-contrib

```

The following packages were upgraded successfully:

| Package | Installed version |
|---|---|
| postgresql17 | 17.12 |
| postgresql17-server | 17.12 |
| postgresql17-libs | 17.12 |
| postgresql17-contrib | 17.12 |

Verify the installed RPM package versions:

```bash
rpm -q postgresql17 postgresql17-server postgresql17-libs postgresql17-contrib

```

All four packages returned PostgreSQL version 17.12.

Verify the installed binaries:

```bash

/usr/pgsql-17/bin/postgres --version

/usr/pgsql-17/bin/psql --version

```

Expected result:

```text

postgres (PostgreSQL) 17.12

psql (PostgreSQL) 17.12

```

---

## 9. Start PostgreSQL

Start the service:

```bash

sudo systemctl start postgresql-17

```

Verify service status:

```bash

sudo systemctl status postgresql-17

```

Verify that PostgreSQL accepts connections:

```bash

/usr/pgsql-17/bin/pg_isready \

   -h 127.0.0.1 \

   -p 5432

```

Expected result:

```text

127.0.0.1:5432 - accepting connections

```

---

## 10. Post-upgrade validation

### 10.1 Confirm PostgreSQL version

Connect to PostgreSQL:

```bash

sudo -iu postgres

/usr/pgsql-17/bin/psql -p 5432 -d postgres

```

Run:

```sql

SELECT version();

```

Observed result: PostgreSQL 17.12.

### 10.2 Verify database availability

```sql

SELECT

     datname,

     datallowconn,

     datconnlimit,

     pg_size_pretty(

         pg_database_size(datname)

     ) AS database_size

FROM pg_database

WHERE datistemplate = false

ORDER BY datname;

```

All six non-template databases were available and allowed connections.

### 10.3 Verify logical replication

```sql

SELECT

     pid,

     usename,

     application_name,

     client_addr,

     state,

     sync_state,

     sent_lsn,

     write_lsn,

     flush_lsn,

     replay_lsn

FROM pg_stat_replication;

```

Verify the slot:

```sql

SELECT

     slot_name,

     slot_type,

     database,

     active,

     restart_lsn,

     confirmed_flush_lsn

FROM pg_replication_slots;

```

Observed result:

- `employee_sub` remained present.

- The slot was active.

- The publisher connection returned to `streaming`.

- The subscriber connection was visible from `<subscriber_private_ip>`.

This confirmed that the logical replication connection recovered after the upgrade.

### 10.4 Rebuild the identified B-tree index

In `suta_shop`, rebuild the identified index:

```sql

REINDEX INDEX CONCURRENTLY

     patch_lab.idx_bpchar_unrestricted;

```

The command completed successfully.

Validate the index:

```sql

SELECT

     i.indexrelid::regclass AS index_name,

     i.indisvalid,

     i.indisready,

     i.indislive,

     pg_size_pretty(

         pg_relation_size(i.indexrelid)

     ) AS index_size

FROM pg_index i

WHERE i.indexrelid =

     'patch_lab.idx_bpchar_unrestricted'::regclass;

```

Observed result:

| Validation | Result |
|---|---|
| `indisvalid` | true |
| `indisready` | true |
| `indislive` | true |
| Index size | 16 kB |

### 10.5 Review database activity and errors

```sql

SELECT

     datname,

     numbackends,

     xact_commit,

     xact_rollback,

     deadlocks,

     conflicts

FROM pg_stat_database

WHERE datname NOT IN ('template0', 'template1')

ORDER BY datname;

```

Observed result:

- No deadlocks reported.

- No conflicts reported.

- All six databases appeared in the statistics.

- `suta_shop` had two client backends at the time of the check.

These counters reflect statistics since their last reset, not a lifetime history.

### 10.6 Confirm service state

```bash

sudo systemctl is-active postgresql-17

```

Observed result:

```text

active

```

---

## 11. Upgrade results

| Check | Result |
|---|---|
| PostgreSQL packages upgraded | PASS |
| Server binary version | 17.12 |
| Client binary version | 17.12 |
| PostgreSQL service started | PASS |
| Database connectivity | PASS |
| Six databases available | PASS |
| Logical replication streaming | PASS |
| Logical replication slot active | PASS |
| Identified index rebuilt | PASS |
| Index validity checks | PASS |
| Final service status | PASS |

**Overall result: Successful PostgreSQL 17.11 to 17.12 minor-version upgrade.**

One backup assurance item remains open: the archives passed `pg_restore --list`, but a full restore test has not yet been completed.

---

## 12. Rollback considerations

A minor-version upgrade is simpler than a major-version upgrade because the PostgreSQL data format remains compatible within the same major release. Nevertheless, rollback must be planned before the maintenance window.

### Scenario A: PostgreSQL 17.12 fails to start

1\. Stop the PostgreSQL service:

```bash

sudo systemctl stop postgresql-17

```

2\. Review the PostgreSQL log:

```bash

sudo tail -100 "/opt/pgsql/data/log/postgresql-$(date +%a).log"

```

3\. Check package versions:

```bash

rpm -qa | grep '^postgresql17'

```

4\. Check the systemd override and configuration files.

5\. Investigate missing libraries, permissions, configuration errors, and package installation problems.

Do not initialize a new cluster or overwrite the existing data directory during initial troubleshooting.

### Scenario B: Return to PostgreSQL 17.11 binaries

If the issue is confirmed to be caused by the new binaries, a package downgrade may be considered if the exact 17.11 packages remain available from a trusted repository or package cache.

**Before proceeding:** Stop PostgreSQL and preserve the current data directory and relevant logs using a filesystem snapshot or an appropriate backup. Do not overwrite the existing cluster. Confirm that the exact PostgreSQL 17.11 packages are available before proceeding.

Example command, subject to package availability:

```bash

sudo dnf downgrade \

   postgresql17 \

   postgresql17-server \

   postgresql17-libs \

   postgresql17-contrib

```

This is a contingency example, not a rollback that was performed during this lab.

Verify the package versions and compatibility before restarting the service.

### Scenario C: Restore from logical backups

If package rollback is insufficient or the cluster is damaged:

1\. Preserve the failed cluster and its logs for investigation.

2\. Prepare a clean recovery environment.

3\. Install a compatible PostgreSQL 17 version.

4\. Initialize or prepare the recovery cluster as appropriate.

5\. Restore global objects and database backups.

6\. Restore configuration carefully.

7\. Validate database contents, roles, permissions, extensions, and replication.

Global objects can be restored using:

```bash

psql -p 5432 -U postgres \

   -d postgres \

   -f /path/to/globals_17_11.sql

```

A custom-format database can be restored using:

```bash

pg_restore \

   -p 5432 \

   -U postgres \

   -d target_database \

   /path/to/database_17_11.dump

```

**Important:** Do not restore backups over the active production cluster without a recovery plan. Confirm the target database, restore behavior, ownership, privileges, and required extensions first.

### Rollback limitations

- The logical backups represent the database state when the dumps were taken. Changes made afterward may not be included.

- A package downgrade is not a substitute for a tested recovery plan.

- Logical replication may require separate recovery and subscriber validation.

- Configuration changes made after the backup may need to be reapplied.

- The backup archives from this exercise have not yet passed a full restore test.

---

## 13. Lessons learned

### 1. Review release notes before every upgrade

A minor upgrade is not simply a package installation. Release notes can identify additional maintenance requirements, including index rebuilds and backup considerations.

### 2. Back up more than database contents

A complete preparation process includes:

- Database dumps.

- Global objects.

- PostgreSQL configuration.

- systemd service overrides.

- Replication information.

- Package versions.

### 3. Verify backups instead of assuming they are good

`pg_restore --list` is useful for checking archive readability, but it does not prove that the backup can be restored. A separate test restore should be part of the maintenance process.

### 4. Check logical replication before and after the upgrade

A successful PostgreSQL restart does not automatically prove that replication is healthy. Validate the publisher connection and replication slot independently.

### 5. Understand index maintenance requirements

PostgreSQL release notes can require rebuilding indexes affected by specific fixes. Identify affected indexes before the maintenance window and plan the required maintenance.

### 6. Validate the application-facing database service

After restarting PostgreSQL, verify connectivity, database availability, replication, and error logs before declaring the maintenance complete.

### 7. Keep rollback separate from the upgrade procedure

A rollback plan should identify the required packages, backup files, configuration, recovery steps, and expected data-loss exposure before the upgrade begins.

---

## 14. Recommended improvements for future upgrades

The following improvements are recommended before treating this procedure as a production-ready standard:

- Perform a complete restore test in an isolated database or recovery environment.

- Capture pre- and post-upgrade application connection tests.

- Record exact package versions and repository information.

- Record the start and end time of the maintenance window.

- Review PostgreSQL logs for warnings and errors after startup.

- Confirm replication lag and subscriber-side health, not only publisher-side streaming.

- Maintain a documented rollback decision point.

- Store sensitive backup files securely and outside the public Git repository.

---

## 15. References

- PostgreSQL 17.12 Release Notes: https://www.postgresql.org/docs/17/release-17-12.html

- PostgreSQL 17 Documentation — Upgrading a PostgreSQL Cluster: https://www.postgresql.org/docs/17/upgrading.html

- PostgreSQL Versioning Policy: https://www.postgresql.org/support/versioning/

---

## 16. Final status

**Status: COMPLETED**

PostgreSQL was successfully upgraded from 17.11 to 17.12 on `suta-dev-pg-vm`.

The service restarted successfully, all six databases were available, logical replication resumed streaming, and the identified B-tree index was rebuilt and validated.

The next operational improvement is a full backup restore test to confirm recoverability.
