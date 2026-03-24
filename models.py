"""Database models for incident response tracking."""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "incidents.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            severity TEXT NOT NULL CHECK(severity IN ('SEV1', 'SEV2', 'SEV3', 'SEV4')),
            status TEXT NOT NULL DEFAULT 'Open'
                CHECK(status IN ('Open', 'Triaged', 'Mitigating', 'Resolved', 'Postmortem Complete')),
            owner TEXT,
            affected_services TEXT,
            customer_impact TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            detection_method TEXT,
            root_cause TEXT,
            postmortem_summary TEXT
        );

        CREATE TABLE IF NOT EXISTS timeline_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id INTEGER NOT NULL,
            event_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            event_type TEXT NOT NULL,
            description TEXT NOT NULL,
            author TEXT,
            FOREIGN KEY (incident_id) REFERENCES incidents(id)
        );

        CREATE TABLE IF NOT EXISTS action_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            assignee TEXT,
            priority TEXT CHECK(priority IN ('P0', 'P1', 'P2', 'P3')),
            status TEXT DEFAULT 'Open' CHECK(status IN ('Open', 'In Progress', 'Done')),
            due_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (incident_id) REFERENCES incidents(id)
        );
    """
    )
    conn.commit()
    conn.close()


def seed_data():
    """Insert sample incident data for demonstration."""
    conn = get_db()

    if conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] > 0:
        conn.close()
        return

    incidents = [
        (
            "Payment Service Outage",
            "Payment processing API returning 500 errors for all transactions",
            "SEV1",
            "Postmortem Complete",
            "Alice Chen",
            "payment-api, checkout-service",
            "All users unable to complete purchases",
            "2024-03-15 09:23:00",
            "2024-03-15 11:45:00",
            "Automated alerting",
            "Database connection pool exhaustion due to connection leak in ORM upgrade",
            "Connection pool leak introduced in v2.3.1 ORM migration. Rollback restored service. Fix deployed in v2.3.2 with connection lifecycle management.",
        ),
        (
            "Search Latency Degradation",
            "Search API P99 latency increased from 200ms to 2.5s",
            "SEV2",
            "Postmortem Complete",
            "Bob Martinez",
            "search-api, elasticsearch",
            "Search results loading slowly for 30% of users",
            "2024-04-02 14:10:00",
            "2024-04-02 16:30:00",
            "Customer report",
            "Elasticsearch index corruption after automated reindexing job",
            "Reindexing job ran during peak hours causing resource contention. Rescheduled to off-peak window.",
        ),
        (
            "Auth Token Expiry Bug",
            "Users being logged out unexpectedly after token refresh failure",
            "SEV2",
            "Resolved",
            "Carol Park",
            "auth-service, user-api",
            "Intermittent logouts affecting ~15% of active sessions",
            "2024-04-18 08:00:00",
            "2024-04-18 12:15:00",
            "Customer report",
            "Race condition in token refresh endpoint under concurrent requests",
            None,
        ),
        (
            "CDN Cache Invalidation Failure",
            "Static assets serving stale content after deployment",
            "SEV3",
            "Resolved",
            "Dan Kim",
            "cdn, deployment-pipeline",
            "Some users seeing old UI after release",
            "2024-05-01 10:30:00",
            "2024-05-01 11:00:00",
            "Internal QA",
            "Cache purge webhook not firing due to deployment script change",
            None,
        ),
        (
            "Memory Leak in Notification Service",
            "Notification service pods OOMKilled repeatedly",
            "SEV2",
            "Mitigating",
            "Eva Johnson",
            "notification-service, kubernetes",
            "Push notifications delayed by 5-15 minutes",
            "2024-05-10 16:45:00",
            None,
            "Automated alerting",
            None,
            None,
        ),
        (
            "API Rate Limiting Misconfiguration",
            "Enterprise customers hitting rate limits at normal usage levels",
            "SEV3",
            "Open",
            "Frank Lee",
            "api-gateway",
            "Enterprise tier customers receiving 429 errors",
            "2024-05-12 09:00:00",
            None,
            "Customer report",
            None,
            None,
        ),
    ]

    for inc in incidents:
        conn.execute(
            """INSERT INTO incidents (title, description, severity, status, owner,
               affected_services, customer_impact, created_at, resolved_at,
               detection_method, root_cause, postmortem_summary)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            inc,
        )

    timeline_events = [
        (1, "2024-03-15 09:23:00", "Detection", "PagerDuty alert: payment-api error rate > 50%", "Monitoring"),
        (1, "2024-03-15 09:28:00", "Triage", "Confirmed SEV1 — all payment processing down", "Alice Chen"),
        (1, "2024-03-15 09:35:00", "Investigation", "Identified DB connection pool exhaustion in metrics", "Alice Chen"),
        (1, "2024-03-15 10:15:00", "Mitigation", "Initiated rollback to v2.3.0", "Bob Martinez"),
        (1, "2024-03-15 11:00:00", "Mitigation", "Rollback complete, payments recovering", "Bob Martinez"),
        (1, "2024-03-15 11:45:00", "Resolution", "Full service restored, error rates back to baseline", "Alice Chen"),
        (2, "2024-04-02 14:10:00", "Detection", "Customer reported slow search results", "Support"),
        (2, "2024-04-02 14:25:00", "Triage", "Confirmed P99 latency spike in Grafana", "Bob Martinez"),
        (2, "2024-04-02 15:00:00", "Investigation", "Traced to ES reindexing job running during peak", "Bob Martinez"),
        (2, "2024-04-02 15:45:00", "Mitigation", "Killed reindexing job, latency recovering", "Dan Kim"),
        (2, "2024-04-02 16:30:00", "Resolution", "Latency back to baseline", "Bob Martinez"),
        (5, "2024-05-10 16:45:00", "Detection", "K8s OOMKilled alerts for notification pods", "Monitoring"),
        (5, "2024-05-10 17:00:00", "Triage", "Confirmed memory growth pattern in heap dumps", "Eva Johnson"),
        (5, "2024-05-10 17:30:00", "Mitigation", "Increased pod memory limits as temporary measure", "Eva Johnson"),
    ]

    for evt in timeline_events:
        conn.execute(
            "INSERT INTO timeline_events (incident_id, event_time, event_type, description, author) VALUES (?, ?, ?, ?, ?)",
            evt,
        )

    action_items = [
        (1, "Add connection pool monitoring and alerting", "Alice Chen", "P0", "Done", "2024-03-22"),
        (1, "Implement connection lifecycle management in ORM layer", "Bob Martinez", "P0", "Done", "2024-03-29"),
        (1, "Add automated DB connection pool load tests to CI", "Carol Park", "P1", "Done", "2024-04-05"),
        (1, "Document ORM upgrade runbook", "Alice Chen", "P2", "Done", "2024-04-12"),
        (2, "Reschedule reindexing to off-peak hours (2-4 AM)", "Bob Martinez", "P0", "Done", "2024-04-05"),
        (2, "Add resource quota limits for batch ES operations", "Dan Kim", "P1", "In Progress", "2024-04-19"),
        (2, "Create search latency SLO dashboard", "Bob Martinez", "P2", "Open", "2024-04-30"),
        (5, "Profile heap allocation patterns in notification service", "Eva Johnson", "P0", "In Progress", "2024-05-17"),
        (5, "Evaluate upgrade to latest notification library version", "Eva Johnson", "P1", "Open", "2024-05-24"),
    ]

    for ai in action_items:
        conn.execute(
            "INSERT INTO action_items (incident_id, title, assignee, priority, status, due_date) VALUES (?, ?, ?, ?, ?, ?)",
            ai,
        )

    conn.commit()
    conn.close()
