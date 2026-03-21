"""
Unit tests for IntentPredictor (packages/modules/intent_predictor.py)
Coverage target: 75%
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestIntentPredictor:
    """Unit tests for IntentPredictor."""

    @pytest.fixture
    def predictor(self, mock_scribe, mock_router, mock_prompt_manager):
        from modules.intent_predictor import IntentPredictor
        # IntentPredictor calls load_master_model() in __init__ which reads
        # from master_model table via scribe.db_path. mock_scribe has a real
        # DB backed by test_db (with all migrations applied) so this works.
        return IntentPredictor(
            scribe=mock_scribe,
            router=mock_router,
            prompt_manager=mock_prompt_manager
        )

    def test_initialization(self, predictor):
        """IntentPredictor initialises without error."""
        assert predictor is not None

    def test_prompt_manager_required(self, mock_scribe, mock_router):
        """IntentPredictor raises DependencyError when prompt_manager is None."""
        from modules.intent_predictor import IntentPredictor
        from modules.container import DependencyError
        with pytest.raises(DependencyError):
            IntentPredictor(scribe=mock_scribe, router=mock_router, prompt_manager=None)

    def test_load_master_model_returns_dict(self, predictor):
        """load_master_model() returns a dict."""
        model = predictor.load_master_model()
        assert isinstance(model, dict)

    def test_get_recent_commands_returns_list(self, predictor):
        """get_recent_commands() returns a list."""
        commands = predictor.get_recent_commands()
        assert isinstance(commands, list)

    def test_predict_next_commands_returns_list(self, predictor, mock_router):
        """predict_next_commands() returns a list even with empty history."""
        mock_router.call_model.return_value = "[]"
        mock_router.generate.return_value = "[]"
        result = predictor.predict_next_commands()
        assert isinstance(result, list)

    def test_analyze_temporal_patterns_returns_dict(self, predictor):
        """analyze_temporal_patterns() returns a dict."""
        result = predictor.analyze_temporal_patterns()
        assert isinstance(result, dict)
