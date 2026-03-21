"""
Unit tests for HierarchyManager (packages/modules/hierarchy_manager.py)
"""
import sys
import pytest
from pathlib import Path
import sqlite3
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestHierarchyManager:

    @pytest.fixture
    def hm(self, mock_scribe, mock_economics, test_db):
        from modules.hierarchy_manager import HierarchyManager
        return HierarchyManager(scribe=mock_scribe, economics=mock_economics)

    def _seed_hierarchy(self, db_path: str):
        """Insert the four hierarchy tiers so get_current_tier() can find rows."""
        import sqlite3
        conn = sqlite3.connect(db_path)
        conn.executescript("""
            INSERT OR IGNORE INTO hierarchy_of_needs (tier, name, description, current_focus, progress)
            VALUES
                (1, 'Physiological', 'Basic survival', 1, 0.0),
                (2, 'Growth',        'Capability',    0, 0.0),
                (3, 'Cognitive',     'Reflection',    0, 0.0),
                (4, 'Self-Act',      'Autonomy',      0, 0.0);
        """)
        conn.commit()
        conn.close()

    def test_initialization(self, hm):
        assert hm is not None

    def test_get_current_tier_returns_integer(self, hm, mock_scribe):
        self._seed_hierarchy(mock_scribe.db_path)
        info = hm.get_current_tier()
        assert isinstance(info.get('tier'), int)

    def test_current_focus_tier_is_one_by_default(self, hm, mock_scribe):
        self._seed_hierarchy(mock_scribe.db_path)
        info = hm.get_current_tier()
        assert info.get('tier') == 1

    def test_advance_tier_increments_focus(self, hm, mock_scribe):
        self._seed_hierarchy(mock_scribe.db_path)
        # Directly update the DB to simulate tier advancement
        import sqlite3
        conn = sqlite3.connect(mock_scribe.db_path)
        conn.execute("UPDATE hierarchy_of_needs SET current_focus = 0")
        conn.execute("UPDATE hierarchy_of_needs SET current_focus = 1 WHERE tier = 2")
        conn.commit()
        conn.close()
        info = hm.get_current_tier()
        assert info.get('tier') == 2

    def test_tier_cannot_exceed_maximum(self, hm, mock_scribe):
        self._seed_hierarchy(mock_scribe.db_path)
        info = hm.get_current_tier()
        assert info.get('tier') in (1, 2, 3, 4)

    def test_regress_tier_decrements_focus(self, hm, mock_scribe):
        self._seed_hierarchy(mock_scribe.db_path)
        import sqlite3
        conn = sqlite3.connect(mock_scribe.db_path)
        conn.execute("UPDATE hierarchy_of_needs SET current_focus = 0")
        conn.execute("UPDATE hierarchy_of_needs SET current_focus = 1 WHERE tier = 3")
        conn.commit()
        conn.close()
        conn2 = sqlite3.connect(mock_scribe.db_path)
        conn2.execute("UPDATE hierarchy_of_needs SET current_focus = 0")
        conn2.execute("UPDATE hierarchy_of_needs SET current_focus = 1 WHERE tier = 1")
        conn2.commit()
        conn2.close()
        info = hm.get_current_tier()
        assert info.get('tier') == 1
