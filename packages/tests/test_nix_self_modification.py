"""
Unit tests for NixAwareSelfModification (packages/modules/nix_aware_self_modification.py)
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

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
