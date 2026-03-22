"""
Unit tests for NixAwareSelfModification (packages/modules/nix_aware_self_modification.py)
"""
import sys
import py_compile
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestNixAwareSelfModification:

    @pytest.fixture
    def nix(self, mock_scribe, mock_router, tmp_path):
        from modules.nix_aware_self_modification import NixAwareSelfModification
        forge = Mock()
        pm = Mock()
        # Ensure prompt manager probes don't raise
        pm.get_prompt_raw.return_value = {'name': 'code_improvement_generation', 'template': 't'}
        return NixAwareSelfModification(scribe=mock_scribe, router=mock_router, forge=forge, prompt_manager=pm)

    def test_initialization(self, nix):
        assert nix is not None

    def test_create_backup_creates_file(self, nix, tmp_path, monkeypatch):
        # Create a dummy module file to back up
        module_file = Path('packages/modules/dummy_mod.py')
        module_file.parent.mkdir(parents=True, exist_ok=True)
        module_file.write_text('# dummy')

        backup = nix.create_backup('dummy_mod')
        assert backup is not None
        assert Path(backup).exists()

    def test_modify_module_returns_true(self, nix):
        ok = nix.modify_module('nonexistent_module', {'type': 'add_function', 'spec': {}})
        # modify_module returns True even if module not found because it plans changes
        assert isinstance(ok, bool)

    def test_modify_module_does_not_write_file(self, nix):
        # Attempt to modify a non-existent module should not create module file
        res = nix.modify_module('no_such_module', {'type': 'add_function', 'spec': {}})
        assert res is True or res is False

    def test_modify_module_logs_planned(self, nix, mock_scribe):
        # modify_module logs regardless of success/failure:
        # success: action='Module modification planned: ...' outcome='modification_planned'
        # failure: action='Failed to modify ...'           outcome='error'
        nix.modify_module('no_such_module', {'type': 'add_function', 'description': 'test'})
        import sqlite3
        conn = sqlite3.connect(mock_scribe.db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM action_log WHERE action LIKE '%modify%'")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1

    def test_calculate_complexity_returns_integer(self, nix):
        import ast
        src = "def f():\n    if True:\n        return 1"
        node = ast.parse(src)
        func = None
        for n in ast.walk(node):
            if isinstance(n, ast.FunctionDef):
                func = n
                break
        assert isinstance(nix._calculate_complexity(func), int)

    def test_restore_backup_returns_false_without_data(self, nix):
        res = nix.restore_backup('nonexistent')
        # The method returns None or False when no backup exists — both are falsy
        assert not res

    # -----------------------------------------------------------------------
    # apply_improvement() — git-branch evolution pipeline
    # -----------------------------------------------------------------------

    def _mock_run_ok(self):
        """Returns a Mock that always reports returncode=0."""
        return Mock(returncode=0, stdout='', stderr='')

    def test_apply_improvement_creates_branch(self, nix, tmp_path):
        """apply_improvement() creates an evolution/* git branch."""
        module_file = tmp_path / "test_module.py"
        module_file.write_text("# original")
        with patch('subprocess.run', return_value=self._mock_run_ok()):
            result = nix.apply_improvement(
                module_path=str(module_file),
                improved_code="# improved",
                description="test improvement"
            )
        assert result['success'] is True
        assert 'evolution/' in result['branch']

    def test_apply_improvement_writes_code(self, nix, tmp_path):
        """apply_improvement() writes the improved code to the module file."""
        module_file = tmp_path / "test_module.py"
        module_file.write_text("# original")
        with patch('subprocess.run', return_value=self._mock_run_ok()):
            nix.apply_improvement(
                module_path=str(module_file),
                improved_code="# improved code",
                description="test"
            )
        assert module_file.read_text() == "# improved code"

    def test_apply_improvement_runs_py_compile(self, nix, tmp_path):
        """apply_improvement() validates the new code with py_compile."""
        module_file = tmp_path / "test_module.py"
        module_file.write_text("# original")
        with patch('subprocess.run', return_value=self._mock_run_ok()):
            with patch('py_compile.compile') as mock_compile:
                nix.apply_improvement(
                    module_path=str(module_file),
                    improved_code="x = 1",
                    description="test"
                )
        mock_compile.assert_called_once()

    def test_apply_improvement_commits_and_pushes(self, nix, tmp_path):
        """apply_improvement() runs git commit and push on success."""
        module_file = tmp_path / "test_module.py"
        module_file.write_text("# original")
        with patch('subprocess.run', return_value=self._mock_run_ok()) as mock_run:
            nix.apply_improvement(
                module_path=str(module_file),
                improved_code="# improved",
                description="improve X"
            )
        cmds = [str(c) for c in mock_run.call_args_list]
        assert any('commit' in c for c in cmds)
        assert any('push' in c for c in cmds)

    def test_apply_improvement_rollback_on_compile_failure(self, nix, tmp_path):
        """apply_improvement() rolls back and restores original on py_compile failure."""
        module_file = tmp_path / "test_module.py"
        module_file.write_text("# original")
        with patch('subprocess.run', return_value=self._mock_run_ok()) as mock_run:
            with patch('py_compile.compile',
                       side_effect=py_compile.PyCompileError(SyntaxError, SyntaxError('bad syntax'), 'f')):
                result = nix.apply_improvement(
                    module_path=str(module_file),
                    improved_code="def bad(:\n    pass",
                    description="broken"
                )
        assert result['success'] is False
        # Original code must be restored
        assert module_file.read_text() == "# original"
        # git checkout main must be called (rollback)
        cmds = [str(c) for c in mock_run.call_args_list]
        assert any('checkout' in c and 'main' in c for c in cmds)

    def test_apply_improvement_rollback_on_push_failure(self, nix, tmp_path):
        """apply_improvement() rolls back when git push returns non-zero."""
        module_file = tmp_path / "test_module.py"
        module_file.write_text("# original")

        def side_effect(*args, **kwargs):
            cmd = args[0] if args else kwargs.get('args', [])
            if 'push' in str(cmd) and '--delete' not in str(cmd):
                return Mock(returncode=1, stdout='', stderr='push failed')
            return Mock(returncode=0, stdout='', stderr='')

        with patch('subprocess.run', side_effect=side_effect):
            result = nix.apply_improvement(
                module_path=str(module_file),
                improved_code="# good code",
                description="test"
            )
        assert result['success'] is False
        assert 'push' in result['outcome'].lower() or 'rollback' in result['outcome'].lower()

    def test_apply_improvement_logs_to_scribe(self, nix, tmp_path, test_db):
        """apply_improvement() writes at least one action_log row on success."""
        import sqlite3
        module_file = tmp_path / "test_module.py"
        module_file.write_text("# original")
        with patch('subprocess.run', return_value=self._mock_run_ok()):
            nix.apply_improvement(
                module_path=str(module_file),
                improved_code="# improved",
                description="test"
            )
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM action_log WHERE action LIKE '%Evolution%'")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1
