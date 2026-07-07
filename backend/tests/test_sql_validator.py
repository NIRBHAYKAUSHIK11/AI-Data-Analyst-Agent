"""Tests for SQL validator — read-only, identifier allow-list, LIMIT injection."""
from __future__ import annotations

from app.services.sql_validator import SQLValidator

SCHEMA = {
    "tables": [
        {
            "name": "orders",
            "columns": [
                {"name": "id", "type": "INTEGER", "nullable": False, "pk": True},
                {"name": "customer_id", "type": "INTEGER", "nullable": False, "pk": False},
                {"name": "total", "type": "FLOAT", "nullable": True, "pk": False},
                {"name": "created_at", "type": "TIMESTAMP", "nullable": True, "pk": False},
            ],
            "foreign_keys": [],
        },
        {
            "name": "customers",
            "columns": [
                {"name": "id", "type": "INTEGER", "nullable": False, "pk": True},
                {"name": "name", "type": "VARCHAR", "nullable": True, "pk": False},
            ],
            "foreign_keys": [],
        },
    ]
}


def test_select_passes():
    v = SQLValidator(SCHEMA)
    res = v.validate("SELECT id, total FROM orders WHERE total > 100")
    assert res.is_valid, res.issues
    assert "LIMIT" in res.sql.upper()


def test_unknown_table_rejected():
    v = SQLValidator(SCHEMA)
    res = v.validate("SELECT * FROM secrets")
    assert not res.is_valid
    assert any("Unknown table" in i for i in res.issues)


def test_dml_rejected():
    v = SQLValidator(SCHEMA)
    res = v.validate("DELETE FROM orders")
    assert not res.is_valid


def test_dangerous_function_rejected():
    v = SQLValidator(SCHEMA)
    res = v.validate("SELECT pg_read_file('/etc/passwd')")
    assert not res.is_valid


def test_row_limit_added():
    v = SQLValidator(SCHEMA)
    res = v.validate("SELECT id FROM orders")
    assert "LIMIT 10000" in res.sql or "LIMIT 10000" in res.sql.upper()


def test_aliased_column_passes():
    """Aliases should not be flagged as unknown columns."""
    v = SQLValidator(SCHEMA)
    res = v.validate("SELECT o.id AS order_id FROM orders o")
    assert res.is_valid, res.issues


def test_join_with_alias_passes():
    v = SQLValidator(SCHEMA)
    res = v.validate(
        "SELECT o.id, c.name FROM orders o JOIN customers c ON o.customer_id = c.id"
    )
    assert res.is_valid, res.issues
