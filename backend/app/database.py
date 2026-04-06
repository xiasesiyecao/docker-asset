from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path("data/docker_asset.db")

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS image_asset (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_code TEXT NOT NULL UNIQUE,
        image_name TEXT NOT NULL,
        image_alias TEXT,
        harbor_project TEXT NOT NULL,
        harbor_repository TEXT NOT NULL,
        common_tags TEXT,
        usage_desc TEXT,
        team_name TEXT,
        owner_name TEXT NOT NULL,
        owner_email TEXT,
        status TEXT NOT NULL DEFAULT 'draft',
        reuse_level TEXT DEFAULT 'recommended',
        runtime_type TEXT,
        base_image TEXT,
        content_summary TEXT,
        startup_desc TEXT,
        env_desc TEXT,
        volume_desc TEXT,
        port_desc TEXT,
        confidence_level TEXT DEFAULT 'medium',
        last_verified_at TEXT,
        last_verified_by TEXT,
        remark TEXT,
        created_by TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_by TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        is_deleted INTEGER NOT NULL DEFAULT 0
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_image_name ON image_asset (image_name)",
    "CREATE INDEX IF NOT EXISTS idx_harbor_repo ON image_asset (harbor_project, harbor_repository)",
    "CREATE INDEX IF NOT EXISTS idx_owner_name ON image_asset (owner_name)",
    "CREATE INDEX IF NOT EXISTS idx_status ON image_asset (status)",
    "CREATE INDEX IF NOT EXISTS idx_runtime_type ON image_asset (runtime_type)",
    """
    CREATE TABLE IF NOT EXISTS build_source (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        image_asset_id INTEGER NOT NULL,
        source_type TEXT NOT NULL,
        gitlab_project_url TEXT NOT NULL,
        gitlab_project_name TEXT,
        branch_or_tag TEXT,
        build_file_path TEXT NOT NULL,
        build_context_path TEXT,
        ci_file_path TEXT,
        script_file_path TEXT,
        source_desc TEXT,
        created_by TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_by TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        is_deleted INTEGER NOT NULL DEFAULT 0
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_build_source_asset_id ON build_source (image_asset_id)",
    "CREATE INDEX IF NOT EXISTS idx_build_source_project_name ON build_source (gitlab_project_name)",
    "CREATE INDEX IF NOT EXISTS idx_build_source_type ON build_source (source_type)",
    """
    CREATE TABLE IF NOT EXISTS build_source_snapshot (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        build_source_id INTEGER NOT NULL,
        content_text TEXT NOT NULL,
        content_format TEXT NOT NULL,
        version_no INTEGER NOT NULL,
        is_latest INTEGER NOT NULL DEFAULT 1,
        source_mode TEXT NOT NULL DEFAULT 'manual_input',
        created_by TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_snapshot_build_source_id ON build_source_snapshot (build_source_id)",
    "CREATE INDEX IF NOT EXISTS idx_snapshot_latest ON build_source_snapshot (build_source_id, is_latest)",
    """
    CREATE TABLE IF NOT EXISTS image_dependency_tag (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        image_asset_id INTEGER NOT NULL,
        dependency_name TEXT NOT NULL,
        dependency_version TEXT,
        dependency_type TEXT,
        created_by TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_dependency_asset_id ON image_dependency_tag (image_asset_id)",
    "CREATE INDEX IF NOT EXISTS idx_dependency_name ON image_dependency_tag (dependency_name)",
    """
    CREATE TABLE IF NOT EXISTS asset_change_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        image_asset_id INTEGER NOT NULL,
        operation_type TEXT NOT NULL,
        changed_fields TEXT,
        change_remark TEXT,
        created_by TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_change_log_asset_id ON asset_change_log (image_asset_id)",
]


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as connection:
        for statement in SCHEMA_STATEMENTS:
            connection.execute(statement)


@contextmanager
def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

