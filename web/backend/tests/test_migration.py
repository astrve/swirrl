"""Real Alembic migration tests against a file-based SQLite DB."""

import os
import tempfile

import pytest
import sqlalchemy as sa
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError

from alembic import command


def _cfg(db_url: str) -> Config:
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _urls(db_path: str) -> tuple[str, str]:
    """Return (async_url, sync_url) with forward-slash path for Windows compat."""
    fwd = db_path.replace("\\", "/")
    return f"sqlite+aiosqlite:///{fwd}", f"sqlite:///{fwd}"


def test_migration_upgrade_downgrade() -> None:
    """Smoke: upgrade head then downgrade base without error."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    async_url, _ = _urls(db_path)
    try:
        command.upgrade(_cfg(async_url), "head")
        command.downgrade(_cfg(async_url), "base")
    finally:
        os.unlink(db_path)


def test_profile_default_partial_index() -> None:
    """uq_profile_default_per_user: one default profile max per user."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    async_url, sync_url = _urls(db_path)
    engine = create_engine(sync_url)
    try:
        command.upgrade(_cfg(async_url), "head")

        u1 = "00000000-0000-0000-0000-000000000001"
        u2 = "00000000-0000-0000-0000-000000000002"

        with engine.begin() as conn:
            conn.execute(sa.text("PRAGMA foreign_keys=ON"))
            conn.execute(
                sa.text(
                    "INSERT INTO user_account"
                    " (id, username, hashed_password, is_active, is_admin, created_at)"
                    " VALUES (:id, :uname, 'x', 1, 0, datetime('now'))"
                ),
                [{"id": u1, "uname": "u1"}, {"id": u2, "uname": "u2"}],
            )
            conn.execute(
                sa.text(
                    "INSERT INTO profile"
                    " (id, owner_id, name, is_default, steps_config, created_at, updated_at)"
                    " VALUES (:id, :oid, 'p1', 1, '{}', datetime('now'), datetime('now'))"
                ),
                {"id": "10000000-0000-0000-0000-000000000001", "oid": u1},
            )
            # Different user — must succeed
            conn.execute(
                sa.text(
                    "INSERT INTO profile"
                    " (id, owner_id, name, is_default, steps_config, created_at, updated_at)"
                    " VALUES (:id, :oid, 'p3', 1, '{}', datetime('now'), datetime('now'))"
                ),
                {"id": "10000000-0000-0000-0000-000000000003", "oid": u2},
            )

        # Second default for u1 must violate partial unique index
        with pytest.raises(IntegrityError), engine.begin() as conn:
            conn.execute(
                sa.text(
                    "INSERT INTO profile"
                    " (id, owner_id, name, is_default, steps_config, created_at, updated_at)"
                    " VALUES (:id, :oid, 'p2', 1, '{}', datetime('now'), datetime('now'))"
                ),
                {"id": "10000000-0000-0000-0000-000000000002", "oid": u1},
            )
    finally:
        engine.dispose()
        os.unlink(db_path)
