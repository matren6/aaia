"""
Integration test: end-to-end evolution pipeline
(NixAwareSelfModification.apply_improvement + EvolutionManager wiring)
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


@pytest.mark.integration
class TestEvolutionPipeline:

    @pytest.fixture
    def nix(self, mock_scribe, mock_router, mock_prompt_manager):
        from modules.nix_aware_self_modification import NixAwareSelfModification
        return NixAwareSelfModification(
            scribe=mock_scribe,
            router=mock_router,
            forge=Mock(),
            prompt_manager=mock_prompt_manager
        )

    def test_apply_improvement_end_to_end(self, nix, tmp_path):
        """Full pipeline: branch created, code written, compiled, committed, pushed."""
        module_file = tmp_path / "target_module.py"
        module_file.write_text("def old():\n    pass\n")

        with patch('subprocess.run',
                   return_value=Mock(returncode=0, stdout='', stderr='')) as mock_run:
            result = nix.apply_improvement(
                module_path=str(module_file),
                improved_code="def new():\n    return True\n",
                description="refactor old to new"
            )

        assert result['success'] is True
        assert 'evolution/' in result['branch']
        # New code written to disk
        assert module_file.read_text() == "def new():\n    return True\n"
        # Verify key git commands were issued
        git_cmds = [str(c) for c in mock_run.call_args_list]
        assert any('checkout' in c and '-b' in c for c in git_cmds)
        assert any('commit' in c for c in git_cmds)
        assert any('push' in c for c in git_cmds)

    def test_apply_improvement_rollback_restores_file(self, nix, tmp_path):
        """On compile failure, original code is restored and success is False."""
        import py_compile
        module_file = tmp_path / "module.py"
        module_file.write_text("def original():\n    pass\n")

        with patch('subprocess.run',
                   return_value=Mock(returncode=0, stdout='', stderr='')):
            with patch('py_compile.compile',
                       side_effect=py_compile.PyCompileError(
                           SyntaxError, SyntaxError('bad'), 'f')):
                result = nix.apply_improvement(
                    module_path=str(module_file),
                    improved_code="def bad(:\n",
                    description="broken improvement"
                )

        assert result['success'] is False
        assert module_file.read_text() == "def original():\n    pass\n"

    def test_evolution_manager_wires_apply_improvement(
            self, mock_scribe, mock_router, mock_prompt_manager):
        """EvolutionManager._execute_optimization_task calls apply_improvement."""
        from modules.evolution import EvolutionManager

        modification = Mock()
        modification.apply_improvement.return_value = {
            'success': True,
            'branch': 'evolution/20250101-router',
            'outcome': 'Pushed branch evolution/20250101-router'
        }
        diagnosis = Mock()
        diagnosis.perform_full_diagnosis.return_value = {
            'bottlenecks': [], 'improvement_opportunities': [],
            'recommended_actions': [], 'performance': {'error_rate': 0}
        }
        diagnosis.analyze_own_code.return_value = {
            'complexities': [{'function': 'heavy', 'complexity': 12}],
            'improvements': [{'module': 'router', 'code': '# better',
                               'description': 'simplify routing'}]
        }
        mock_prompt_manager.get_prompt_raw.side_effect = (
            lambda n: {'name': n, 'template': 't'}
        )
        mock_prompt_manager.get_prompt.return_value = {
            'prompt': 'p', 'system_prompt': 's'
        }

        em = EvolutionManager(
            scribe=mock_scribe, router=mock_router,
            forge=Mock(), diagnosis=diagnosis,
            modification=modification, prompt_manager=mock_prompt_manager
        )
        result = em._execute_optimization_task({'task': 'optimize router'})

        modification.apply_improvement.assert_called_once()
        assert 'evolution/' in result or 'router' in result.lower()
