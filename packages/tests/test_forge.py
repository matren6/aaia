"""
Unit tests for Forge (packages/modules/forge.py)
"""
import sys
import pytest
from pathlib import Path
import sqlite3
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestForge:

    @pytest.fixture
    def tools_config(self, tmp_path):
        class C:
            pass
        c = C()
        c.tools_dir = str(tmp_path / "tools")
        c.backup_dir = str(tmp_path / "backups")
        c.execution_timeout = 5
        c.max_tool_size_kb = 10
        c.sandbox_mode = True
        return c

    @pytest.fixture
    def forge(self, mock_scribe, mock_router, mock_prompt_manager, tools_config):
        from modules.forge import Forge
        return Forge(router=mock_router, scribe=mock_scribe, prompt_manager=mock_prompt_manager, tools_config=tools_config)

    def test_initialization(self, forge):
        assert forge is not None

    def test_check_code_safety_passes_pure_computation(self, forge):
        issues = forge._check_code_safety("result = 1 + 1")
        assert isinstance(issues, list)
        assert len(issues) == 0

    def test_check_code_safety_blocks_subprocess(self, forge):
        issues = forge._check_code_safety("import subprocess\nsubprocess.call(['ls'])")
        assert any('subprocess' in i.lower() for i in issues)

    def test_check_code_safety_blocks_eval(self, forge):
        """eval() calls are detected as unsafe."""
        issues = forge._check_code_safety("result = eval('1+1')")
        assert any('eval' in i.lower() for i in issues)

    def test_check_code_safety_blocks_exec(self, forge):
        """exec() calls are detected as unsafe."""
        issues = forge._check_code_safety("exec('import os')")
        assert any('exec' in i.lower() for i in issues)

    def test_extract_code_from_response_strips_markdown(self, forge):
        resp = "```python\ndef execute():\n    result = 1\n    return result\n```"
        code = forge._extract_code_from_response(resp)
        assert 'def execute' in code

    def test_validate_tool_code_accepts_valid_python(self, forge):
        code = "def execute():\n    result = 1\n    return result"
        res = forge.validate_tool_code(code)
        assert res.get('valid') is True
        assert res.get('has_execute') is True

    def test_validate_tool_code_rejects_syntax_error(self, forge):
        code = "def execute(:\n    pass"
        res = forge.validate_tool_code(code)
        assert res.get('valid') is False

    def test_list_tools_returns_list(self, forge):
        tools = forge.list_tools()
        assert isinstance(tools, list)

    def test_create_tool_calls_prompt_manager_and_writes_file(self, forge, mock_prompt_manager, mock_router, tools_config):
        # Arrange: make router generate code when create_tool requests AI generation
        mock_router.route_request.return_value = ('model', {})
        mock_router.call_model.return_value = "```python\ndef execute():\n    result = 42\n    return result\n```"
        # Ensure prompt manager has required prompt
        mock_prompt_manager.get_prompt_raw.return_value = {'name': 'forge_code_generation', 'template': 'gen'}
        mock_prompt_manager.get_prompt.return_value = {'prompt': 'generate code', 'system_prompt': 'sys'}

        metadata = forge.create_tool('mytool', 'desc', code=None)
        assert metadata['name'] == 'mytool'
        # File should exist
        p = Path(metadata['path'])
        assert p.exists()

