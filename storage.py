"""Pluggable contact-submission storage layer for VantaCore.

Switch backends solely via Azure App Settings (no route changes needed):
- DB_BACKEND=none       (default) Do not persist; email-only.
- DB_BACKEND=sqlite     Local parameterized SQLite testing (optional SQLITE_PATH).
- DB_BACKEND=azure_sql  Azure SQL Database Free Offer (requires `pyodbc` and AZURE_SQL_CONNECTION_STRING).
- DB_BACKEND=cosmos     Azure Cosmos DB Free Tier (requires `azure-cosmos`, COSMOS_ENDPOINT, COSMOS_KEY).

All SQL paths MUST use parameterized queries (never string concatenation/f-strings).
"""

from contextlib import closing
from datetime import datetime, timezone
import hashlib
import logging
import os
import sqlite3
import uuid

logger = logging.getLogger(__name__)


def build_submission_record(
    *,
    audience,
    name,
    email,
    message,
    project_ref=None,
    company="",
    service_needed="",
    biz_timeline="",
    biz_budget="",
    idea_type="General",
    engagement_type="",
    platforms="",
    timeframe="",
    budget="",
    problem="",
    details="",
    client_ip="",
    secret_salt="",
):
    """Create a normalized, DB-ready dictionary for any storage backend."""
    ip_hash = ""
    if client_ip:
        ip_hash = hashlib.sha256(f"{secret_salt}:{client_ip}".encode("utf-8")).hexdigest()[:24]

    return {
        "id": str(uuid.uuid4()),
        "partitionKey": audience or "business",  # ready for Cosmos DB partition key
        "created_at": datetime.now(timezone.utc).isoformat(),
        "audience": audience or "business",
        "project_id": project_ref["id"] if project_ref else "",
        "project_title": project_ref["title"] if project_ref else "",
        "name": name,
        "email": email,
        "message": message,
        "company": company,
        "service_needed": service_needed,
        "biz_timeline": biz_timeline,
        "biz_budget": biz_budget,
        "idea_type": idea_type or "General",
        "engagement_type": engagement_type,
        "platforms": platforms,
        "timeframe": timeframe,
        "budget": budget,
        "problem": problem,
        "details": details,
        "ip_hash": ip_hash,
    }


class SubmissionStore:
    backend_name = "base"

    def save(self, record):
        raise NotImplementedError


class NoOpSubmissionStore(SubmissionStore):
    backend_name = "none"

    def save(self, record):
        return False


class SQLiteSubmissionStore(SubmissionStore):
    """Parameterized SQLite store for local testing without extra packages."""

    backend_name = "sqlite"

    def __init__(self, db_path=None):
        self.db_path = db_path or os.getenv("SQLITE_PATH", "vantacore_submissions.db")
        self._init_schema()

    def _init_schema(self):
        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS contact_submissions (
                        id TEXT PRIMARY KEY,
                        created_at TEXT NOT NULL,
                        audience TEXT NOT NULL,
                        project_id TEXT,
                        project_title TEXT,
                        name TEXT NOT NULL,
                        email TEXT NOT NULL,
                        message TEXT NOT NULL,
                        company TEXT,
                        service_needed TEXT,
                        biz_timeline TEXT,
                        biz_budget TEXT,
                        idea_type TEXT,
                        engagement_type TEXT,
                        platforms TEXT,
                        timeframe TEXT,
                        budget TEXT,
                        problem TEXT,
                        details TEXT,
                        ip_hash TEXT
                    )
                    """
                )

    def save(self, record):
        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO contact_submissions (
                        id, created_at, audience, project_id, project_title,
                        name, email, message, company, service_needed,
                        biz_timeline, biz_budget, idea_type, engagement_type,
                        platforms, timeframe, budget, problem, details, ip_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record["id"],
                        record["created_at"],
                        record["audience"],
                        record["project_id"],
                        record["project_title"],
                        record["name"],
                        record["email"],
                        record["message"],
                        record["company"],
                        record["service_needed"],
                        record["biz_timeline"],
                        record["biz_budget"],
                        record["idea_type"],
                        record["engagement_type"],
                        record["platforms"],
                        record["timeframe"],
                        record["budget"],
                        record["problem"],
                        record["details"],
                        record["ip_hash"],
                    ),
                )
        return True


class AzureSQLSubmissionStore(SubmissionStore):
    """Ready-to-enable Azure SQL Database store (Free Offer compatible).

    To activate later:
      1. Create an Azure SQL Database (Serverless Free Offer).
      2. Add `pyodbc` to requirements.txt.
      3. Set App Settings:
           DB_BACKEND=azure_sql
           AZURE_SQL_CONNECTION_STRING=Driver={ODBC Driver 18 for SQL Server};Server=...
    """

    backend_name = "azure_sql"

    def __init__(self, conn_str=None):
        import pyodbc  # imported lazily so base installs stay lightweight

        self.pyodbc = pyodbc
        self.conn_str = conn_str or os.getenv("AZURE_SQL_CONNECTION_STRING", "")
        if not self.conn_str:
            raise RuntimeError("AZURE_SQL_CONNECTION_STRING is required when DB_BACKEND=azure_sql")
        self._init_schema()

    def _init_schema(self):
        with self.pyodbc.connect(self.conn_str) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='contact_submissions' AND xtype='U')
                CREATE TABLE contact_submissions (
                    id NVARCHAR(64) PRIMARY KEY,
                    created_at NVARCHAR(40) NOT NULL,
                    audience NVARCHAR(32) NOT NULL,
                    project_id NVARCHAR(80),
                    project_title NVARCHAR(160),
                    name NVARCHAR(120) NOT NULL,
                    email NVARCHAR(180) NOT NULL,
                    message NVARCHAR(MAX) NOT NULL,
                    company NVARCHAR(160),
                    service_needed NVARCHAR(120),
                    biz_timeline NVARCHAR(80),
                    biz_budget NVARCHAR(80),
                    idea_type NVARCHAR(40),
                    engagement_type NVARCHAR(40),
                    platforms NVARCHAR(200),
                    timeframe NVARCHAR(160),
                    budget NVARCHAR(120),
                    problem NVARCHAR(2000),
                    details NVARCHAR(3000),
                    ip_hash NVARCHAR(64)
                )
                """
            )
            conn.commit()

    def save(self, record):
        with self.pyodbc.connect(self.conn_str) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO contact_submissions (
                    id, created_at, audience, project_id, project_title,
                    name, email, message, company, service_needed,
                    biz_timeline, biz_budget, idea_type, engagement_type,
                    platforms, timeframe, budget, problem, details, ip_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["id"],
                    record["created_at"],
                    record["audience"],
                    record["project_id"],
                    record["project_title"],
                    record["name"],
                    record["email"],
                    record["message"],
                    record["company"],
                    record["service_needed"],
                    record["biz_timeline"],
                    record["biz_budget"],
                    record["idea_type"],
                    record["engagement_type"],
                    record["platforms"],
                    record["timeframe"],
                    record["budget"],
                    record["problem"],
                    record["details"],
                    record["ip_hash"],
                ),
            )
            conn.commit()
        return True


class CosmosSubmissionStore(SubmissionStore):
    """Ready-to-enable Azure Cosmos DB store (Free Tier compatible).

    To activate later:
      1. Create a Cosmos DB NoSQL account (enable Free Tier) with partition key `/partitionKey`.
      2. Add `azure-cosmos` to requirements.txt.
      3. Set App Settings:
           DB_BACKEND=cosmos
           COSMOS_ENDPOINT=https://<account>.documents.azure.com:443/
           COSMOS_KEY=<key>
           COSMOS_DATABASE=vantacore
           COSMOS_CONTAINER=contact_submissions
    """

    backend_name = "cosmos"

    def __init__(self):
        from azure.cosmos import CosmosClient  # imported lazily

        endpoint = os.getenv("COSMOS_ENDPOINT", "")
        key = os.getenv("COSMOS_KEY", "")
        db_name = os.getenv("COSMOS_DATABASE", "vantacore")
        container_name = os.getenv("COSMOS_CONTAINER", "contact_submissions")
        if not endpoint or not key:
            raise RuntimeError("COSMOS_ENDPOINT and COSMOS_KEY are required when DB_BACKEND=cosmos")

        client = CosmosClient(endpoint, credential=key)
        database = client.get_database_client(db_name)
        self.container = database.get_container_client(container_name)

    def save(self, record):
        self.container.create_item(body=record)
        return True


def get_submission_store():
    backend = os.getenv("DB_BACKEND", "none").strip().lower()
    try:
        if backend == "sqlite":
            return SQLiteSubmissionStore()
        if backend == "azure_sql":
            return AzureSQLSubmissionStore()
        if backend == "cosmos":
            return CosmosSubmissionStore()
    except Exception:
        logger.exception("Failed to initialize DB_BACKEND=%s; falling back to none", backend)
    return NoOpSubmissionStore()
