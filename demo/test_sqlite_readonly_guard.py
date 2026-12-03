"""Regression proof for SQLite DDL/write protection in the combined Optics checkout.

The preparation script applies the proposed SQLite-only PRAGMA guard to the
pinned upstream SQLAlchemy engine in an isolated CI checkout. These tests
prove the guard blocks data writes and schema changes before they persist.
"""

import sqlite3

import pytest

from optics_framework.common.error import Code, OpticsError
from optics_framework.engines.databases.sqlalchemy import SQLAlchemyDatabase


@pytest.fixture
def sqlite_path(tmp_path):
    path = tmp_path / "readonly-regression.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE orders (order_id TEXT PRIMARY KEY, status TEXT NOT NULL)")
        connection.execute("INSERT INTO orders VALUES ('ORD-9001', 'pending')")
    return path


@pytest.mark.parametrize(
    "statement",
    [
        "DELETE FROM orders",
        "DROP TABLE orders",
        "CREATE TABLE made_by_test (value TEXT)",
        "ALTER TABLE orders RENAME TO renamed",
    ],
)
def test_sqlite_write_and_ddl_statements_are_blocked_before_persistence(sqlite_path, statement):
    # Use a fresh engine for every operation so the test also covers a newly
    # created pooled connection receiving PRAGMA query_only before the query.
    engine = SQLAlchemyDatabase({"url": f"sqlite:///{sqlite_path}"})
    try:
        with pytest.raises(OpticsError) as raised:
            engine.query(statement)
        assert raised.value.code == Code.E1002
    finally:
        engine.close()

    with sqlite3.connect(sqlite_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert "orders" in tables
        assert "made_by_test" not in tables
        assert "renamed" not in tables
        assert connection.execute(
            "SELECT order_id, status FROM orders"
        ).fetchall() == [("ORD-9001", "pending")]


def test_sqlite_read_queries_still_work_with_query_only_guard(sqlite_path):
    engine = SQLAlchemyDatabase({"url": f"sqlite:///{sqlite_path}"})
    try:
        assert engine.query("SELECT status FROM orders WHERE order_id = 'ORD-9001'") == [
            {"status": "pending"}
        ]
    finally:
        engine.close()
