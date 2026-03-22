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

    def test_sandbox_script_contains_tool_api_url(self, forge, tools_config, tmp_path):
        """_create_sandbox_script() injects TOOL_API_URL into the sandbox environment."""
        tool_path = tmp_path / "mytool.py"
        tool_path.write_text("def execute(): return 1")
        import tempfile
        in_f = tempfile.NamedTemporaryFile(suffix='.json', delete=False, mode='w')
        in_f.write('{}'); in_f.close()
        out_f = tempfile.NamedTemporaryFile(suffix='.json', delete=False)
        out_f.close()
        script_path = forge._create_sandbox_script(tool_path, in_f.name, out_f.name)
        content = Path(script_path).read_text()
        assert 'TOOL_API_URL' in content
        assert '127.0.0.1' in content

    def test_wrap_tool_code_injects_tool_state(self, forge):
        """_wrap_tool_code() injects a ToolState class into the generated code."""
        code = "def execute(**kwargs):\n    result = 1\n    return result"
        wrapped = forge._wrap_tool_code('mytool', 'desc', code, {})
        assert 'ToolState' in wrapped

    def test_wrap_tool_code_tool_state_reads_writes(self, forge, tmp_path):
        """ToolState in wrapped code persists values across instantiations."""
        state_dir = tmp_path / "state"
        state_dir.mkdir()
        code = "def execute(**kwargs):\n    result = 1\n    return result"
        wrapped = forge._wrap_tool_code('persist_tool', 'desc', code, {})
        # Replace the relative path with an absolute one (forward slashes for exec safety)
        abs_state = str(state_dir / "persist_tool.json").replace('\\', '/')
        wrapped = wrapped.replace("tools/state/persist_tool.json", abs_state)
        exec_globals = {}
        exec(compile(wrapped, '<wrapped>', 'exec'), exec_globals)
        ToolState = exec_globals['ToolState']
        s1 = ToolState()
        s1['counter'] = 42
        s1.save()
        s2 = ToolState()
        assert s2['counter'] == 42

    def test_wrap_tool_code_state_file_path_scoped_to_tool(self, forge):
        """_wrap_tool_code() scopes the state file to the tool's own name."""
        wrapped = forge._wrap_tool_code('scoped_tool', 'desc', 'pass', {})
        assert 'scoped_tool.json' in wrapped

    def test_check_code_safety_allows_own_state_access(self, forge):
        """_check_code_safety() allows read/write of tools/state/<tool_name>.json."""
        code = (
            "import json\n"
            "def execute(**kwargs):\n"
            "    with open('tools/state/mytool.json', 'w') as f:\n"
            "        json.dump({}, f)\n"
            "    result = True\n"
            "    return result\n"
        )
        result = forge.check_code_safety(code)
        assert result.get('safe') is True

    def test_check_code_safety_blocks_cross_tool_state_access(self, forge):
        """_check_code_safety() blocks access to another tool's state file."""
        code = (
            "def execute(**kwargs):\n"
            "    with open('tools/state/other_tool.json') as f:\n"
            "        data = f.read()\n"
            "    result = data\n"
            "    return result\n"
        )
        result = forge.check_code_safety(code, tool_name='mytool')
        assert result.get('safe') is False

    def test_forge_creates_state_directory(self, tools_config):
        """Forge.__init__() creates tools/state/ directory."""
        from modules.forge import Forge
        forge = Forge(
            scribe=Mock(), router=Mock(), prompt_manager=Mock(),
            tools_config=tools_config
        )
        state_dir = Path(tools_config.tools_dir) / "state"
        assert state_dir.exists()

