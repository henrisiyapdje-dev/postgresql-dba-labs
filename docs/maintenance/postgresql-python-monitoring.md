# PostgreSQL Monitoring with Python

## 1. Project Overview

This project demonstrates how to build a PostgreSQL database monitoring tool using Python and the `psycopg` library.

The monitoring script connects to a PostgreSQL database, collects database performance and maintenance statistics, identifies potential issues, and generates timestamped monitoring reports.

The goal is to automate basic PostgreSQL health checks and demonstrate how Python can support database administration tasks.

## 2. Environment

| Component | Configuration |
|---|---|
| Operating System | CentOS Stream 9 |
| Python | 3.9.21 |
| PostgreSQL | 17.11 |
| Database | perf_lab |
| PostgreSQL Port | 5434 |
| Python Library | psycopg 3.2.13 |
| Virtual Environment | Python venv |

## 3. Monitoring Features

The Python monitoring script collects the following PostgreSQL statistics:

| Monitoring Feature | Description |
|---|---|
| Database Information | Displays the current database name and database size. |
| Active Connections | Counts active database connections and raises a warning when the threshold is reached. |
| Long-Running Queries | Identifies queries running longer than 30 seconds. |
| Dead Tuples | Identifies tables with estimated dead tuples and raises a warning at 1,000 or more. |
| Index Usage | Reviews index scan statistics and flags ordinary indexes with zero scans. |
| Table I/O Statistics | Reports table blocks read and blocks found in PostgreSQL shared buffers. |
| Cache Hit Ratio | Calculates the database-wide cache hit ratio and warns when it falls below 90%. |

The script also generates a final monitoring status based on the checks performed.

## 4. Alert Thresholds

The monitoring script uses the following thresholds for this lab:

| Check | Threshold | Action |
|---|---|---|
| Active Connections | 10 or more | Warning |
| Long-Running Queries | More than 30 seconds | Warning |
| Dead Tuples | 1,000 or more | Warning |
| Index Usage | Zero scans on ordinary indexes | Review recommendation |
| Cache Hit Ratio | Below 90% | Warning |

**Important considerations:**

- These thresholds are examples for this lab environment. Production thresholds should be adjusted based on workload and database requirements.
- Dead tuple counts are estimates from PostgreSQL statistics.
- An index with zero scans is not automatically safe to remove. Review workload patterns and index dependencies first.
- A low cache hit ratio should be investigated alongside workload, memory, and I/O statistics.
- The final monitoring status can show WARNING because of an index review recommendation, even when no critical database issue is detected.

## 5. Running the Monitoring Script

### Step 1: Activate the Python virtual environment

```bash
source venv/bin/activate
```

### Step 2: Run the monitoring script

```bash
python monitor.py
```

### Step 3: Review the monitoring report

The script displays the monitoring report in the terminal, including database information, connection activity, query activity, table maintenance statistics, index usage, table I/O, and cache hit ratio.

### Step 4: Review generated log files

The script saves timestamped reports in the `logs/` directory.

Example:

```text
logs/
├── monitor_20261130_143451.log
└── monitor_20261130_143802.log
```

## 6. Logging and Log Retention


The monitoring script automatically saves each report as a timestamped log file.

Log directory:

```text
logs/
```

Example filename:

```text
monitor_20261130_143802.log
```

The script implements a 30-day log retention policy:

- Log files matching `monitor_*.log` are checked when the script starts.
- Files with modification times older than 30 days are automatically deleted.
- Recent monitoring reports are preserved.
- A new timestamped report is generated for each execution.

The retention feature was tested by creating a temporary log file dated 31 days in the past. After running the monitoring script, the test file was successfully deleted.

## 7. Project Structure

The Python monitoring project on the Linux VM uses the following structure:

```text
postgres-monitor/
├── monitor.py
├── logs/
│   └── monitor_YYYYMMDD_HHMMSS.log
└── venv/
```

## 8. Technical Implementation
The monitoring tool uses:
- Python: Controls the monitoring workflow and processes database statistics.
- psycopg: Establishes the connection between Python and PostgreSQL.
- PostgreSQL system views: Retrieves database activity, index usage, table statistics, and I/O information.
- Python datetime: Generates timestamps and calculates the log retention cutoff.
- Python os module: Creates the log directory, lists log files, checks file modification times, and removes expired logs.


## 9. Project Outcome
The project demonstrates how to use Python to automate PostgreSQL monitoring tasks.

The tool successfully connects to PostgreSQL, collects monitoring statistics, identifies conditions requiring attention, generates timestamped reports, and automatically removes log files older than 30 days.

This project provides a foundation for future enhancements such as scheduled monitoring, email alerts, and centralized monitoring dashboards.
