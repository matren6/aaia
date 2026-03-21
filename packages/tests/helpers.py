"""
Shared test utility functions.
Import these in any test file with: from tests.helpers import ...
"""
import sqlite3
import json
from contextlib import contextmanager
from unittest.mock import patch


def create_test_prompt_template(name: str, task_type: str = "general",
                                complexity: str = "low") -> dict:
    """Returns a minimal valid prompt template dict for use in tests."""
    return {
        "name": name,
        "description": f"Test prompt: {name}",
        "template": "Test template with {param}",
        "parameters": [{"name": "param", "type": "string", "required": False}],
        "system_prompt": "Test system prompt.",
        "model_preferences": {"task_type": task_type, "complexity": complexity},
        "metadata": {"version": "1.0", "created_by": "test"}
    }


def assert_db_row_exists(db_path: str, table: str, where: str) -> None:
    """
    Asserts that at least one row exists in `table` matching `where`.
    Example: assert_db_row_exists(db, "action_log", "outcome='error'")
    Raises AssertionError if no matching row is found.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}")
    count = cursor.fetchone()[0]
    conn.close()
    assert count > 0, f"Expected row in {table} WHERE {where}, but found none."


def assert_db_row_count(db_path: str, table: str, where: str, expected: int) -> None:
    """Asserts exact row count in table matching where clause."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}")
    count = cursor.fetchone()[0]
    conn.close()
    assert count == expected, (
        f"Expected {expected} row(s) in {table} WHERE {where}, found {count}."
    )


@contextmanager
def capture_log_actions(scribe):
    """
    Context manager that captures all log_action calls made to a real Scribe.
    Usage:
        with capture_log_actions(scribe) as logs:
            module.do_something()
        assert any("expected" in l["action"] for l in logs)
    """
    captured = []
    original = scribe.log_action

    def _capture(action, reasoning="", outcome="", metadata=None):
        captured.append({"action": action, "reasoning": reasoning,
                         "outcome": outcome, "metadata": metadata})
        return original(action, reasoning, outcome)

    scribe.log_action = _capture
    try:
        yield captured
    finally:
        scribe.log_action = original
