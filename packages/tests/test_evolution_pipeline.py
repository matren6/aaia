"""
Unit tests for EvolutionPipeline (packages/modules/evolution_pipeline.py)
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestEvolutionPipeline:

    @pytest.fixture
    def pipeline(self, mock_scribe, mock_router, mock_prompt_manager, test_db):
        from modules.evolution_pipeline import EvolutionPipeline
        forge = Mock()
        diagnosis = Mock()
        modification = Mock()
        evolution = Mock()

        # diagnosis returns something that triggers evolution
        diagnosis.perform_full_diagnosis.return_value = {
            'bottlenecks': [],
            'improvement_opportunities': [{}]*10,
            'performance': {'error_rate': 0}
        }

        # evolution.plan_evolution_cycle returns a plan with tasks
        evolution.plan_evolution_cycle.return_value = {'tasks': [{'task': 'task1'}]}
        evolution.execute_evolution_task.return_value = {'task': 'task1', 'success': True}

        # prompt manager stubs
        mock_prompt_manager.get_prompt_raw.side_effect = lambda name: {'name': name, 'template': 't'}
        mock_prompt_manager.get_prompt.return_value = {'prompt': 'p', 'system_prompt': 's'}

        return EvolutionPipeline(scribe=mock_scribe, router=mock_router, forge=forge, diagnosis=diagnosis, modification=modification, evolution=evolution, prompt_manager=mock_prompt_manager)

    def test_initialization(self, pipeline):
        assert pipeline is not None

    def test_run_pipeline_returns_dict(self, pipeline):
        res = pipeline.run_autonomous_evolution()
        assert isinstance(res, dict)

    def test_pipeline_result_has_status_key(self, pipeline):
        res = pipeline.run_autonomous_evolution()
        assert 'status' in res

    def test_extract_lessons_returns_list(self, pipeline):
        lessons = pipeline.extract_lessons([{'task': 't', 'success': True}], {'tests_run': 1, 'tests_passed': 1, 'tests_failed': 0})
        assert isinstance(lessons, list)

    def test_extract_lessons_forwards_to_vector_memory(self, pipeline):
        """extract_lessons() calls vector_memory.index_lesson() for each lesson."""
        from unittest.mock import Mock
        mock_vm = Mock()
        pipeline.vector_memory = mock_vm
        pipeline.extract_lessons(
            [{"success": True, "task": "optimize parser", "output": "done"}],
            {"tests_passed": 5, "tests_run": 5, "tests_failed": 0}
        )
        mock_vm.index_lesson.assert_called()

    def test_extract_lessons_silent_when_vector_memory_raises(self, pipeline):
        """extract_lessons() does not raise if vector_memory.index_lesson() fails."""
        from unittest.mock import Mock
        mock_vm = Mock()
        mock_vm.index_lesson.side_effect = RuntimeError("chroma down")
        pipeline.vector_memory = mock_vm
        # must not raise
        pipeline.extract_lessons(
            [{"success": True, "task": "t", "output": "ok"}],
            {"tests_passed": 1, "tests_run": 1, "tests_failed": 0}
        )

