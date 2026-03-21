"""
Unit tests for Scribe (packages/modules/scribe.py)
"""
import sys
import sqlite3
from pathlib import Path
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_log_action_writes_row(test_db):
    from modules.scribe import Scribe
    s = Scribe(db_path=test_db)
    # Ensure action exists
    s.log_action("test action", "reasoning", "outcome")

    conn = sqlite3.connect(test_db)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM action_log WHERE action = ?", ("test action",))
    count = cur.fetchone()[0]
    conn.close()
    assert count >= 1
