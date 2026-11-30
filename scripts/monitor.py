import sys
import os
from datetime import datetime, timedelta

project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
log_dir = os.path.join(project_dir, "logs")
os.makedirs(log_dir, exist_ok=True)

retention_days = 30
cutoff_date = datetime.now() - timedelta(days=retention_days)

for filename in os.listdir(log_dir):
    if filename.startswith("monitor_") and filename.endswith(".log"):
        file_path = os.path.join(log_dir, filename)
        file_date = datetime.fromtimestamp(os.path.getmtime(file_path))

        if file_date < cutoff_date:
            os.remove(file_path)

log_file = os.path.join(
    log_dir,
    f"monitor_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
)
class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, message):
        for stream in self.streams:
            stream.write(message)
            stream.flush()

    def flush(self):
        for stream in self.streams:
            stream.flush()

# direct output terminal and the timestamped log file
log_handle = open(log_file, "w")

terminal_stdout = sys.stdout
sys.stdout = Tee(sys.stdout, log_handle)

print("=" * 50)


import psycopg

from psycopg import OperationalError

#add connection string

print("=" * 50)
print("POSTGRESQL DATABASE MONITORING REPORT")
print("Report generated:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
print("=" * 50)

try:
    conn = psycopg.connect(
        host="localhost",
        port=5434,
        dbname="perf_lab",
        user="postgres"
     )

except OperationalError as e:
    print("Database connection failed:", e)
    raise SystemExit(1)

try:
    print("Successfully connected to PostgreSQL!")
    warning_detected = False

    # DATABASE INFORMATION
    print("\n--- DATABASE INFORMATION ---")

    # check database name
    cursor = conn.execute("SELECT current_database();")

    result = cursor.fetchone()

    print("Database name:", result[0])


    # Monitor database size

    cursor = conn.execute(
    "SELECT pg_size_pretty(pg_database_size(current_database()));"

    )

    result = cursor.fetchone()

    print("Database size:", result[0])

    # monitor Active connections

    print("\n--- CONNECTION MONITORING ---")

    cursor = conn.execute(
    """
    SELECT count(*)
    FROM pg_stat_activity
    WHERE state = 'active'
      AND pid <> pg_backend_pid();
    """

    )

    result = cursor.fetchone()

    active_connections = result[0]
    print("Active connections:", active_connections)
    if active_connections >= 10:
        warning_detected = True
        print("WARNING: High number of active connections detected!")

    # Monitor Long Running queries
    print("\n--- QUERY MONITORING ---")

    cursor = conn.execute(
    """
    SELECT
        pid,
        now() - query_start AS duration,
        query
    FROM pg_stat_activity
    WHERE state = 'active'
      AND query_start IS NOT NULL
      AND pid <> pg_backend_pid()
      AND now() - query_start > interval '30 seconds'
    ORDER BY duration DESC;
    """
    )

    results = cursor.fetchall()

    print("\nLong-running queries:")

    if not results:
        print("No long-running queries detected.")
    for row in results:
        print("WARNING: Long-running query detected!")
        warning_detected = True
        print("PID:", row[0])
        print("Duration:", row[1])
        print("Query:", row[2])
        print("------------------")

    # Monitor dead tuples using pg_stat_user_tables
    print("\n--- TABLE MAINTENANCE MONITORING ---")

    cursor = conn.execute(
    """
    SELECT
        schemaname,
        relname,
        n_live_tup,
        n_dead_tup
    FROM pg_stat_user_tables
    WHERE n_dead_tup > 0
    ORDER BY n_dead_tup DESC;
    """
    )

    results = cursor.fetchall()

    print("\nTables with dead tuples:")

    if not results:
        print("No tables with dead tuples detected.")

    for row in results:
        dead_tuples = row[3]

        print(
              "Schema:", row[0],
              "| Table:", row[1],
              "| Live tuples:", row[2],
              "| Dead tuples:", dead_tuples
        )

        if dead_tuples >= 1000:
            warning_detected = True
            print("WARNING: High number of dead tuples detected!")

    # Monitor Index usage using pg_stat_user_indexes
    print("\n--- INDEX MONITORING ---")

    cursor = conn.execute(
    """
    SELECT
        s.schemaname,
        s.relname,
        s.indexrelname,
        s.idx_scan,
        i.indisprimary,
        i.indisunique
    FROM pg_stat_user_indexes s
    JOIN pg_index i
        ON s.indexrelid = i.indexrelid
    ORDER BY s.idx_scan ASC;
    """
    )

    results = cursor.fetchall()

    print("\nIndex usage:")

    if not results:
        print("No index usage statistics available.")

    for row in results:

        print(
            "Schema:", row[0],
	    "| Table:", row[1],
	    "| Index:", row[2],
	    "| Index scans:", row[3]
        )

        if row[3] == 0 and not row[4] and not row[5]:
            warning_detected = True
            print("REVIEW: Index has zero scans. Check before considering removal!")

   # Monitor Table reads and cache hits (pg_statio_user_tables)
    print("\n--- TABLE I/O MONITORING ---")

    cursor = conn.execute(
    """
    SELECT
        schemaname,
        relname,
        heap_blks_read,
        heap_blks_hit
    FROM pg_statio_user_tables
    ORDER BY heap_blks_read DESC;
    """
    )
    results = cursor.fetchall()

    print("\nTable reads and cache hits:")

    if not results:
        print("No table I/O statistics available.")
    for row in results:

        print(
            "Schema:", row[0],
            "| Table:", row[1],
            "| Blocks read:", row[2],
            "| Cache hits:", row[3],
        )


    # Monitor database-wide cache hit ratio
    cursor = conn.execute(
        """
        SELECT
            round(
                100.0 * blks_hit /
                NULLIF(blks_hit + blks_read, 0),
                2
            )
        FROM pg_stat_database
        WHERE datname = current_database();
        """
    )

    result = cursor.fetchone()
    cache_hit_ratio = result[0]

    print("\n--- CACHE HIT RATIO ---")

    print("Database cache hit ratio:", cache_hit_ratio, "%")
    if cache_hit_ratio is not None and cache_hit_ratio < 90:
        warning_detected = True
        print("WARNING: Database cache hit ratio is below 90%!")



    print("\n--- FINAL MONITORING STATUS ---")

    if warning_detected:
        print("WARNING: One or more issues require attention.")
    else:
        print("OK: No monitoring warnings detected.")

finally:
    try:
        conn.close()
    finally:
        sys.stdout = terminal_stdout
        log_handle.close()
