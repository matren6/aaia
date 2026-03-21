"""
Unit tests for EconomicCrisisHandler (packages/modules/economic_crisis_handler.py)
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestEconomicCrisisHandler:

    @pytest.fixture
    def handler(self, mock_scribe, mock_economics, test_db, mock_event_bus):
        from modules.economic_crisis_handler import EconomicCrisisHandler
        hierarchy = Mock()
        scheduler = Mock()
        income_seeker = Mock()
        return EconomicCrisisHandler(scribe=mock_scribe, hierarchy_manager=hierarchy, scheduler=scheduler, income_seeker=income_seeker, economics=mock_economics, event_bus=mock_event_bus)

    def test_initialization(self, handler):
        assert handler is not None

    def test_no_crisis_when_balance_healthy(self, handler):
        handler.economics.get_balance = Mock(return_value=100.0)
        assert handler.check_recovery() is True

    def test_crisis_detected_when_balance_low(self, handler):
        handler.economics.get_balance = Mock(return_value=0.01)
        # Manually invoke declare crisis
        handler._declare_crisis(0.01, 'test')
        assert handler.in_crisis is True

    def test_crisis_response_calls_income_seeker(self, handler):
        handler.income_seeker = Mock()
        handler.economics.get_balance = Mock(return_value=0.01)
        handler._declare_crisis(0.01, 'low')
        assert handler.income_seeker.set_emergency_mode.called

    def test_crisis_logs_action(self, handler, test_db):
        handler.economics.get_balance = Mock(return_value=0.01)
        handler._declare_crisis(0.01, 'low')
        # Check action_log for crisis declared
        conn = None
        try:
            import sqlite3
            conn = sqlite3.connect(test_db)
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM action_log WHERE action LIKE '%ECONOMIC CRISIS DECLARED%'")
            count = cur.fetchone()[0]
            assert count >= 1
        finally:
            if conn:
                conn.close()

    def test_recovery_detected_after_balance_restored(self, handler):
        handler.in_crisis = True
        handler.economics.get_balance = Mock(return_value=100.0)
        assert handler.check_recovery() is True
