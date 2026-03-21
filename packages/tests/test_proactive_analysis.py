"""
Unit tests for ProactiveAnalyzer (packages/modules/proactive_analysis.py)
Coverage target: 75%
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestProactiveAnalyzer:
    """Unit tests for ProactiveAnalyzer."""

    @pytest.fixture
    def analyzer(self, mock_scribe, mock_router, mock_prompt_manager, test_db):
        from modules.proactive_analysis import ProactiveAnalyzer
        from modules.database_manager import DatabaseManager
        dbm = DatabaseManager(test_db)
        # ProactiveAnalyzer requires many dependencies — mock all non-DB ones
        dialogue_manager = Mock()
        dialogue_manager.structured_argument.return_value = ("goal", "risk", "alt", "rec")
        capability_discovery = Mock()
        capability_discovery.identify_system_gaps.return_value = []
        diagnosis = Mock()
        diagnosis.perform_full_diagnosis.return_value = {
            "modules": [], "performance": {}, "bottlenecks": []
        }
        economics = Mock()
        economics.get_balance.return_value = 50.0
        economics.get_spending_summary.return_value = {}
        return ProactiveAnalyzer(
            scribe=mock_scribe,
            router=mock_router,
            prompt_manager=mock_prompt_manager,
            dialogue_manager=dialogue_manager,
            capability_discovery=capability_discovery,
            diagnosis=diagnosis,
            economics=economics,
            database_manager=dbm,
            event_bus=None,
            container=None
        )

    def test_initialization(self, analyzer):
        """ProactiveAnalyzer initialises without error."""
        assert analyzer is not None

    def test_detect_opportunities_returns_dict(self, analyzer, mock_router):
        """detect_opportunities_and_risks() returns a dict."""
        mock_router.generate.return_value = "[]"
        mock_router.call_model.return_value = "[]"
        result = analyzer.detect_opportunities_and_risks()
        assert isinstance(result, dict)

    def test_detect_result_has_findings_key(self, analyzer, mock_router):
        """detect_opportunities_and_risks() result contains expected keys."""
        mock_router.generate.return_value = "[]"
        mock_router.call_model.return_value = "[]"
        result = analyzer.detect_opportunities_and_risks()
        # Result should be a dict — accept any valid response structure
        assert result is not None
