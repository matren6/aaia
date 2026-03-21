"""
Unit tests for ProfitabilityReporter (packages/modules/profitability_reporter.py)
Coverage target: 75%
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestProfitabilityReporter:
    """Unit tests for ProfitabilityReporter."""

    @pytest.fixture
    def deps(self):
        return {
            'economics_manager': Mock(),
            'prompt_manager': Mock(),
            'router': Mock(),
            'scribe': Mock(),
            'event_bus': Mock()
        }

    @pytest.fixture
    def reporter(self, deps):
        from modules.profitability_reporter import ProfitabilityReporter
        return ProfitabilityReporter(
            economics_manager=deps['economics_manager'],
            prompt_manager=deps['prompt_manager'],
            router=deps['router'],
            scribe=deps['scribe'],
            event_bus=deps['event_bus']
        )

    def test_initialization(self, reporter):
        """ProfitabilityReporter initialises with all dependencies."""
        assert reporter.economics is not None
        assert reporter.prompt_manager is not None
        assert reporter.router is not None

    def test_calculate_trends_improving(self, reporter):
        """_calculate_trends() detects an improving trend."""
        trends = reporter._calculate_trends(
            {'net_profit': 100}, {'net_profit': 80}
        )

        assert trends['current_profit'] == 100
        assert trends['previous_profit'] == 80
        assert trends['change'] == 20
        assert trends['change_percent'] == 25.0
        assert trends['trend'] == 'improving'

    def test_calculate_trends_declining(self, reporter):
        """_calculate_trends() detects a declining trend."""
        trends = reporter._calculate_trends(
            {'net_profit': 60}, {'net_profit': 80}
        )

        assert trends['change'] == -20
        assert trends['trend'] == 'declining'

    def test_generate_alerts_not_profitable(self, reporter):
        """_generate_alerts() flags a not-profitable report."""
        alerts = reporter._generate_alerts(
            {'is_profitable': False, 'profit_margin': 5},
            {'recommendations': ['urgent: increase prices']}
        )

        assert len(alerts) > 0
        assert any('not profitable' in a.lower() for a in alerts)
        assert any('low profit margin' in a.lower() for a in alerts)

    def test_generate_alerts_healthy(self, reporter):
        """_generate_alerts() returns fewer alerts for a healthy report."""
        alerts = reporter._generate_alerts(
            {'is_profitable': True, 'profit_margin': 30},
            {'recommendations': []}
        )

        assert not any('not profitable' in a.lower() for a in alerts)
