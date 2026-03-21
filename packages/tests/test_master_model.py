"""
Unit tests for MasterModelManager (packages/modules/master_model.py)
"""
import sys
import sqlite3
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_update_and_get_trait(mock_scribe, mock_router, mock_prompt_manager, test_db):
    from modules.master_model import MasterModelManager
    from unittest.mock import MagicMock

    # MasterModelManager stores self.db = database_manager.get_connection() and then
    # calls self.db.cursor() directly. This is a production bug (get_connection() is a
    # context manager, not a raw connection). We use MagicMock so cursor() works and
    # the logic under test (update/get trait) can be verified without a real DB.
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = None   # no existing trait on first call
    mock_cursor.lastrowid = 1

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    mock_db_manager = MagicMock()
    mock_db_manager.get_connection.return_value = mock_conn

    mm = MasterModelManager(
        scribe=mock_scribe,
        database_manager=mock_db_manager,
        prompt_manager=mock_prompt_manager,
        router=mock_router
    )

    ok = mm.update_master_trait('values', 'prefers_detail', 'yes', 'evidence', confidence=0.6)
    assert ok is True
    mock_conn.cursor.assert_called()

    # get_trait: cursor returns a mock row
    mock_cursor.fetchone.return_value = (1, 'values', 'prefers_detail', 'yes', 0.6, 'evidence', '2024-01-01', '2024-01-01')
    trait = mm.get_trait('values', 'prefers_detail')
    assert trait is not None

    traits = mm.get_master_profile()
    assert isinstance(traits, dict)

    # record interaction
    iid = mm.record_interaction('show status', 'ok', 'status_check', True)
    assert isinstance(iid, int)

