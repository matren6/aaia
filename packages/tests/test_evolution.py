"""
Unit tests for EvolutionManager (packages/modules/evolution.py)
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestEvolutionManager:

    @pytest.fixture
    def evolution(self, mock_scribe, mock_router, mock_prompt_manager, test_db):
        from modules.evolution import EvolutionManager
        forge = Mock()
        diagnosis = Mock()
        modification = Mock()

        # Diagnosis should return a predictable structure
        diagnosis.perform_full_diagnosis.return_value = {
            'bottlenecks': [],
            'improvement_opportunities': [],
            'recommended_actions': [] ,
            'performance': {'error_rate': 0}
        }

        # Ensure prompts used by EvolutionManager are present
        mock_prompt_manager.get_prompt_raw.side_effect = lambda name: {'name': name, 'template': 't'}
        mock_prompt_manager.get_prompt.return_value = {'prompt': 'p', 'system_prompt': 's'}

        return EvolutionManager(scribe=mock_scribe, router=mock_router, forge=forge, diagnosis=diagnosis, modification=modification, prompt_manager=mock_prompt_manager)

    def test_initialization(self, evolution):
        assert evolution is not None

    def test_plan_evolution_cycle_returns_dict(self, evolution):
        plan = evolution.plan_evolution_cycle()
        assert isinstance(plan, dict)
        assert 'goals' in plan

    def test_plan_evolution_cycle_includes_tasks(self, evolution):
        plan = evolution.plan_evolution_cycle()
        assert isinstance(plan.get('tasks'), list)

    def test_execute_evolution_task_returns_result_dict(self, evolution):
        res = evolution.execute_evolution_task({'task': 'analyze system'})
        assert isinstance(res, dict)
        assert 'success' in res

    def test_execute_optimization_task_returns_string(self, evolution):
        # Make diagnosis.analyze_own_code return complexities
        evolution.diagnosis.analyze_own_code.return_value = {'complexities': [1], 'improvements': ['x']}
        out = evolution._execute_optimization_task({'task': 'optimize router'})
        assert isinstance(out, str)

    def test_execute_creation_task_calls_forge(self, evolution):
        evolution.forge.create_tool.return_value = {'name': 'tool'}
        out = evolution._execute_creation_task({'task': 'create tool', 'description': 'desc'})
        evolution.forge.create_tool.assert_called()
        assert 'Created tool' in out or 'Failed to create' in out

    def test_get_evolution_history_returns_list(self, evolution):
        hist = evolution.get_evolution_history()
        assert isinstance(hist, list)

    def test_execute_optimization_calls_apply_improvement(self, evolution):
        """When improvements exist, _execute_optimization_task calls apply_improvement."""
        evolution.diagnosis.analyze_own_code.return_value = {
            'complexities': [{'function': 'f', 'complexity': 10}],
            'improvements': [{'module': 'router', 'code': '# better',
                               'description': 'simplify router'}]
        }
        evolution.modification.apply_improvement.return_value = {
            'success': True,
            'branch': 'evolution/20250101-router',
            'outcome': 'Pushed branch evolution/20250101-router'
        }
        result = evolution._execute_optimization_task({'task': 'optimize router'})
        evolution.modification.apply_improvement.assert_called_once()
        assert 'evolution/' in result or 'router' in result.lower()
