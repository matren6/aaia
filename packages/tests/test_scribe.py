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
    s.log_action("test action", "reasoning", "outcome")

    import sqlite3
    conn = sqlite3.connect(test_db)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM action_log WHERE action = ?", ("test action",))
    count = cur.fetchone()[0]
    conn.close()
    assert count >= 1


def test_log_action_forwards_to_vector_memory_when_set(test_db):
    """log_action() calls vector_memory.index_action() when vm is set."""
    from modules.scribe import Scribe
    from unittest.mock import Mock
    s = Scribe(db_path=test_db)
    mock_vm = Mock()
    s.vector_memory = mock_vm
    s.log_action("index this action", "reasoning", "outcome")
    mock_vm.index_action.assert_called_once()


def test_log_action_silent_when_vector_memory_raises(test_db):
    """log_action() does not raise if vector_memory.index_action() fails."""
    from modules.scribe import Scribe
    from unittest.mock import Mock
    s = Scribe(db_path=test_db)
    mock_vm = Mock()
    mock_vm.index_action.side_effect = RuntimeError("chroma unavailable")
    s.vector_memory = mock_vm
    s.log_action("test action", "reasoning", "outcome")  # must not raise
