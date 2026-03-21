"""
Unit tests for LLMInteractionTracker (packages/modules/llm_tracker.py)
Coverage target: 75%
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestLLMInteractionTracker:
    """Unit tests for LLMInteractionTracker."""

    @pytest.fixture
    def tracker(self, test_db, mock_scribe):
        from modules.database_manager import DatabaseManager
        from modules.llm_tracker import LLMInteractionTracker
        dbm = DatabaseManager(test_db)
        return LLMInteractionTracker(database_manager=dbm, scribe=mock_scribe)

    def test_initialization(self, tracker):
        """LLMInteractionTracker initialises without error."""
        assert tracker is not None
        assert tracker.database_manager is not None
        assert tracker.scribe is not None

    def test_log_interaction_returns_id(self, tracker):
        """log_interaction() returns an integer interaction ID."""
        interaction_id = tracker.log_interaction(
            provider="ollama",
            model="phi3",
            prompt="test prompt",
            response="test response",
            tokens_used=10,
            cost=0.0,
            latency_ms=100,
            success=True
        )
        assert isinstance(interaction_id, int)
        assert interaction_id > 0

    def test_log_interaction_writes_row(self, tracker, test_db):
        """log_interaction() writes a row to the llm_interactions table."""
        import sqlite3
        tracker.log_interaction(
            provider="venice",
            model="llama3",
            prompt="hello",
            response="world",
            tokens_used=5,
            cost=0.001,
            latency_ms=50,
            success=True
        )
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM llm_interactions WHERE provider='venice'")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1

    def test_log_failed_interaction_records_error(self, tracker, test_db):
        """log_interaction() with success=False records the error field."""
        import sqlite3
        tracker.log_interaction(
            provider="openai",
            model="gpt-4",
            prompt="failing prompt",
            response="",
            tokens_used=0,
            cost=0.0,
            latency_ms=0,
            success=False,
            error="Connection timeout"
        )
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM llm_interactions WHERE success=0 AND error LIKE '%timeout%'")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1

    def test_get_interaction_stats_returns_dict(self, tracker):
        """get_interaction_stats() returns a dict with expected keys."""
        stats = tracker.get_interaction_stats(hours=24)
        assert isinstance(stats, dict)
        assert "total_interactions" in stats
        assert "success_rate" in stats
        assert "by_provider" in stats

    def test_get_interaction_stats_empty_db(self, tracker):
        """get_interaction_stats() on empty DB returns zero counts."""
        stats = tracker.get_interaction_stats(hours=1)
        assert stats["total_interactions"] == 0
        assert stats["total_cost"] == 0.0

    def test_get_interactions_returns_list(self, tracker):
        """get_interactions() returns a list."""
        result = tracker.get_interactions(limit=10)
        assert isinstance(result, list)
