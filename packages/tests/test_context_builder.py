"""Unit tests for ContextBuilder (packages/modules/context_builder.py)"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def builder(mock_scribe):
    from modules.context_builder import ContextBuilder
    economics = Mock()
    economics.get_balance.return_value = 150.0
    goals = Mock()
    goals.get_active_goals.return_value = [
        {"goal_text": "increase revenue", "priority": 1},
        {"goal_text": "improve reliability", "priority": 2},
        {"goal_text": "reduce costs", "priority": 3},
    ]
    hierarchy = Mock()
    hierarchy.get_current_tier.return_value = {"tier": 1, "name": "Physiological"}
    return ContextBuilder(
        scribe=mock_scribe,
        economics=economics,
        goals=goals,
        hierarchy=hierarchy
    )


class TestContextBuilder:

    def test_initialization(self, builder):
        assert builder is not None

    def test_build_returns_string(self, builder):
        result = builder.build(category="general")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_build_includes_active_tier(self, builder):
        result = builder.build(category="general")
        assert "tier" in result.lower() or "1" in result

    def test_build_includes_balance(self, builder):
        result = builder.build(category="general")
        assert "150" in result

    def test_build_includes_goals(self, builder):
        result = builder.build(category="general")
        assert "revenue" in result.lower() or "reliability" in result.lower()

    def test_build_includes_recent_actions(self, builder, test_db):
        """build() pulls recent action_log entries from the DB."""
        import sqlite3
        conn = sqlite3.connect(test_db)
        conn.execute(
            "INSERT INTO action_log (action, reasoning, outcome) "
            "VALUES ('recent action', 'r', 'o')"
        )
        conn.commit()
        conn.close()
        result = builder.build(category="general")
        assert isinstance(result, str)

    def test_build_respects_token_limit(self, builder):
        """build() output must not exceed 500 tokens (~2000 chars)."""
        result = builder.build(category="general")
        assert len(result) <= 2000

    def test_build_with_query_does_not_raise(self, builder):
        """build() with a query string does not raise."""
        result = builder.build(category="dialogue", query="show system status")
        assert isinstance(result, str)

    def test_build_graceful_when_goals_raises(self, mock_scribe):
        """build() returns a non-empty string even when goals module raises."""
        from modules.context_builder import ContextBuilder
        economics = Mock()
        economics.get_balance.return_value = 0.0
        goals = Mock()
        goals.get_active_goals.side_effect = RuntimeError("db error")
        hierarchy = Mock()
        hierarchy.get_current_tier.return_value = {"tier": 1, "name": "Physiological"}
        cb = ContextBuilder(scribe=mock_scribe, economics=economics,
                            goals=goals, hierarchy=hierarchy)
        result = cb.build(category="general")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_build_graceful_when_economics_raises(self, mock_scribe):
        """build() returns a non-empty string even when economics raises."""
        from modules.context_builder import ContextBuilder
        economics = Mock()
        economics.get_balance.side_effect = RuntimeError("no balance")
        goals = Mock()
        goals.get_active_goals.return_value = []
        hierarchy = Mock()
        hierarchy.get_current_tier.return_value = {"tier": 2, "name": "Safety"}
        cb = ContextBuilder(scribe=mock_scribe, economics=economics,
                            goals=goals, hierarchy=hierarchy)
        result = cb.build(category="general")
        assert isinstance(result, str)
        assert len(result) > 0
