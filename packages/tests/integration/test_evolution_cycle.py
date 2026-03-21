"""
Integration test: Evolution planning cycle end-to-end.
Exercises EvolutionManager + Scribe + DB together through a planning flow.
"""
import sys
import sqlite3
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


@pytest.mark.integration
class TestEvolutionCycle:
    """End-to-end evolution cycle using real Scribe and mocked LLM."""

    @pytest.fixture
    def evolution(self, mock_scribe, mock_router, mock_prompt_manager):
        from modules.evolution import EvolutionManager
        forge = Mock()
        forge.list_tools.return_value = []
        diagnosis = Mock()
        diagnosis.perform_full_diagnosis.return_value = {
            "modules": [], "performance": {}, "bottlenecks": []
        }
        modification = Mock()
        modification.analyze_own_code.return_value = {
            "module": "test", "functions": [], "complexities": [], "improvements": []
        }
        mock_router.call_model.return_value = "[]"
        mock_router.generate.return_value = "[]"
        return EvolutionManager(
            scribe=mock_scribe,
            router=mock_router,
            forge=forge,
            diagnosis=diagnosis,
            modification=modification,
            prompt_manager=mock_prompt_manager
        )

    def test_plan_evolution_cycle_returns_dict(self, evolution):
        """plan_evolution_cycle() returns a dict."""
        result = evolution.plan_evolution_cycle()
        assert isinstance(result, dict)

    def test_plan_has_tasks_key(self, evolution):
        """plan_evolution_cycle() result contains a 'tasks' key with a list."""
        result = evolution.plan_evolution_cycle()
        assert "tasks" in result
        assert isinstance(result["tasks"], list)

    def test_plan_has_goals_key(self, evolution):
        """plan_evolution_cycle() result contains a 'goals' key."""
        result = evolution.plan_evolution_cycle()
        assert "goals" in result

    def test_plan_logs_action(self, evolution, mock_scribe):
        """plan_evolution_cycle() writes at least one row to action_log."""
        import sqlite3
        evolution.plan_evolution_cycle()
        conn = sqlite3.connect(mock_scribe.db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM action_log")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1

    def test_execute_task_returns_dict(self, evolution):
        """execute_evolution_task() returns a dict with a 'success' key."""
        task = {"task": "analyze system performance", "type": "optimization"}
        result = evolution.execute_evolution_task(task)
        assert isinstance(result, dict)
        assert "success" in result

    def test_get_evolution_history_returns_list(self, evolution):
        """get_evolution_history() returns a list."""
        result = evolution.get_evolution_history()
        assert isinstance(result, list)
