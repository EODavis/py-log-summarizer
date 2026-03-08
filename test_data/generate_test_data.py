"""
generate_test_data.py
=====================
Creates two realistic .log files for Project 09:

  app_server.log   — web app: mix of INFO, WARNING, ERROR, CRITICAL
  pipeline.log     — data pipeline: mostly INFO with clustered errors

Run: python test_data/generate_test_data.py
"""

from pathlib import Path

HERE     = Path(__file__).parent
DATA_DIR = HERE / "workspace"

APP_LOG = """\
[2025-03-01 08:00:01] [INFO   ] [api-gateway    ] Server started on port 8080
[2025-03-01 08:01:14] [INFO   ] [auth-service   ] User davis@dsn.ng logged in
[2025-03-01 08:02:33] [INFO   ] [db-pool        ] Connection pool initialised (size=10)
[2025-03-01 08:05:11] [WARNING] [api-gateway    ] Rate limit threshold at 80% for IP 41.58.100.22
[2025-03-01 08:07:45] [INFO   ] [data-pipeline  ] Batch job #1042 started
[2025-03-01 08:09:02] [ERROR  ] [db-pool        ] Connection timeout after 30s — retrying (1/3)
[2025-03-01 08:09:05] [ERROR  ] [db-pool        ] Connection timeout after 30s — retrying (2/3)
[2025-03-01 08:09:08] [INFO   ] [db-pool        ] Connection re-established successfully
[2025-03-01 08:12:00] [INFO   ] [data-pipeline  ] Batch job #1042 completed: 4,200 rows processed
[2025-03-01 08:15:30] [WARNING] [auth-service   ] Failed login attempt for user unknown@test.com
[2025-03-01 08:15:31] [WARNING] [auth-service   ] Failed login attempt for user unknown@test.com
[2025-03-01 08:15:32] [WARNING] [auth-service   ] Failed login attempt for user unknown@test.com
[2025-03-01 08:15:33] [CRITICAL] [auth-service  ] Brute force detected from IP 192.168.1.99 — blocking
[2025-03-01 08:20:00] [INFO   ] [scheduler      ] Scheduled task: daily-report triggered
[2025-03-01 08:21:10] [INFO   ] [api-gateway    ] GET /api/v1/dashboard 200 OK (45ms)
[2025-03-01 08:22:44] [INFO   ] [api-gateway    ] GET /api/v1/users 200 OK (32ms)
[2025-03-01 08:25:00] [ERROR  ] [data-pipeline  ] FileNotFoundError: /data/raw/input_march.csv not found
[2025-03-01 08:25:01] [ERROR  ] [data-pipeline  ] Pipeline aborted — missing input file
[2025-03-01 08:30:00] [INFO   ] [scheduler      ] Retry: daily-report rescheduled in 5 minutes
[2025-03-01 08:35:00] [INFO   ] [scheduler      ] Scheduled task: daily-report triggered (retry)
[2025-03-01 08:35:45] [INFO   ] [data-pipeline  ] Pipeline resumed with fallback dataset
[2025-03-01 09:00:00] [INFO   ] [api-gateway    ] Health check OK
[2025-03-01 09:01:22] [WARNING] [db-pool        ] Slow query detected: SELECT * FROM events took 3.2s
[2025-03-01 09:05:00] [INFO   ] [data-pipeline  ] Batch job #1043 started
[2025-03-01 09:10:00] [INFO   ] [data-pipeline  ] Batch job #1043 completed: 3,800 rows processed
[2025-03-01 09:15:00] [ERROR  ] [api-gateway    ] 500 Internal Server Error on POST /api/v1/ingest
[2025-03-01 09:15:01] [ERROR  ] [api-gateway    ] Traceback: KeyError in payload parser — field 'timestamp' missing
[2025-03-01 09:20:00] [INFO   ] [api-gateway    ] Hotfix deployed — KeyError resolved
[2025-03-01 09:25:00] [INFO   ] [auth-service   ] User amaka@dsn.ng logged in
[2025-03-01 09:30:00] [INFO   ] [db-pool        ] Connection pool health: all 10 connections active
[2025-03-02 08:00:00] [INFO   ] [api-gateway    ] Server restarted after scheduled maintenance
[2025-03-02 08:05:00] [WARNING] [scheduler      ] Task daily-report overdue by 2 minutes
[2025-03-02 08:10:00] [ERROR  ] [db-pool        ] Max retries exceeded — failover to replica DB
[2025-03-02 08:10:05] [CRITICAL] [db-pool       ] Primary database unreachable — failover active
[2025-03-02 08:15:00] [INFO   ] [db-pool        ] Failover successful — replica DB responding
[2025-03-02 08:20:00] [WARNING] [api-gateway    ] Memory usage at 88% — consider scaling
[2025-03-02 08:25:00] [ERROR  ] [data-pipeline  ] JSONDecodeError in batch #1045 — skipping malformed row
[2025-03-02 08:30:00] [INFO   ] [data-pipeline  ] Batch job #1045 completed with 1 skipped row
[2025-03-02 09:00:00] [INFO   ] [api-gateway    ] Health check OK
[2025-03-02 09:30:00] [INFO   ] [auth-service   ] 42 users active in last hour
"""

PIPELINE_LOG = """\
[2025-03-01 06:00:00] [INFO   ] [extractor      ] Starting daily extract from source DB
[2025-03-01 06:01:00] [INFO   ] [extractor      ] Connected to source: dsn-prod-db-01
[2025-03-01 06:05:00] [INFO   ] [extractor      ] Extracted 28,400 records from table: transactions
[2025-03-01 06:06:00] [INFO   ] [extractor      ] Extracted 5,200 records from table: users
[2025-03-01 06:07:00] [WARNING] [extractor      ] Table 'events_archive' has 0 new records today
[2025-03-01 06:10:00] [INFO   ] [transformer    ] Starting data transformation
[2025-03-01 06:10:30] [INFO   ] [transformer    ] Normalising currency fields to NGN
[2025-03-01 06:11:00] [ERROR  ] [transformer    ] ValueError: negative amount in row 4821 — amount=-500
[2025-03-01 06:11:01] [WARNING] [transformer    ] Row 4821 quarantined to /data/quarantine/
[2025-03-01 06:15:00] [INFO   ] [transformer    ] Transformation complete: 28,399 clean rows
[2025-03-01 06:16:00] [INFO   ] [loader         ] Loading to warehouse: dsn-warehouse-01
[2025-03-01 06:20:00] [INFO   ] [loader         ] Load complete: 28,399 rows inserted
[2025-03-01 06:21:00] [INFO   ] [loader         ] Running post-load validation
[2025-03-01 06:22:00] [INFO   ] [loader         ] Validation passed — row counts match
[2025-03-01 06:23:00] [INFO   ] [pipeline       ] Daily pipeline complete. Duration: 23m 0s
[2025-03-02 06:00:00] [INFO   ] [extractor      ] Starting daily extract from source DB
[2025-03-02 06:01:30] [ERROR  ] [extractor      ] Connection refused: dsn-prod-db-01 — retrying
[2025-03-02 06:02:00] [ERROR  ] [extractor      ] Connection refused: dsn-prod-db-01 — retrying
[2025-03-02 06:02:30] [ERROR  ] [extractor      ] Connection refused: dsn-prod-db-01 — retrying
[2025-03-02 06:03:00] [CRITICAL] [extractor     ] All retries exhausted — pipeline aborted
[2025-03-02 06:03:01] [CRITICAL] [pipeline      ] FATAL: daily pipeline failed on 2025-03-02
[2025-03-02 06:10:00] [INFO   ] [extractor      ] Manual restart triggered by operator
[2025-03-02 06:11:00] [INFO   ] [extractor      ] Connected to source: dsn-prod-db-02 (failover)
[2025-03-02 06:20:00] [INFO   ] [extractor      ] Extracted 31,200 records from table: transactions
[2025-03-02 06:21:00] [INFO   ] [transformer    ] Starting data transformation
[2025-03-02 06:25:00] [WARNING] [transformer    ] 3 duplicate records detected and removed
[2025-03-02 06:30:00] [INFO   ] [transformer    ] Transformation complete: 31,197 clean rows
[2025-03-02 06:35:00] [INFO   ] [loader         ] Load complete: 31,197 rows inserted
[2025-03-02 06:36:00] [INFO   ] [loader         ] Validation passed — row counts match
[2025-03-02 06:37:00] [INFO   ] [pipeline       ] Daily pipeline complete (delayed). Duration: 37m 0s
"""


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "app_server.log").write_text(APP_LOG, encoding="utf-8")
    (DATA_DIR / "pipeline.log").write_text(PIPELINE_LOG, encoding="utf-8")
    print(f"✅ Created 2 log files in {DATA_DIR}")
    print(f"   • app_server.log  ({len(APP_LOG.splitlines())} lines)")
    print(f"   • pipeline.log    ({len(PIPELINE_LOG.splitlines())} lines)")


if __name__ == "__main__":
    main()
