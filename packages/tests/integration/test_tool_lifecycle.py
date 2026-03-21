"""
Integration test: Tool lifecycle end-to-end.
Exercises Forge._check_code_safety, validate_tool_code, create_tool, list_tools.
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


@pytest.mark.integration
class TestToolLifecycle:
    """End-to-end tool creation and validation using real Forge logic."""

    @pytest.fixture
    def forge(self, mock_scribe, mock_router, mock_prompt_manager, tmp_path):
        from modules.forge import Forge
        mock_router.route_request.return_value = ("phi3", {})
        cfg = type("C", (), {
            "tools_dir": str(tmp_path / "tools"),
            "backup_dir": str(tmp_path / "backups"),
            "execution_timeout": 5,
            "max_tool_size_kb": 10,
            "sandbox_mode": True,
        })()
        return Forge(
            router=mock_router,
            scribe=mock_scribe,
            prompt_manager=mock_prompt_manager,
            tools_config=cfg
        )

    def test_safe_code_passes_safety_check(self, forge):
        """Pure computation code produces zero safety issues."""
        issues = forge._check_code_safety("result = 1 + 1")
        assert isinstance(issues, list)
        assert len(issues) == 0

    def test_unsafe_code_blocked_subprocess(self, forge):
        """Code importing subprocess is flagged as unsafe."""
        issues = forge._check_code_safety(
            "import subprocess\nsubprocess.run(['ls'])"
        )
        assert len(issues) > 0

    def test_unsafe_code_blocked_exec(self, forge):
        """Code importing shutil is flagged as unsafe."""
        issues = forge._check_code_safety("import shutil\nshutil.rmtree('/')")
        assert len(issues) > 0

    def test_validate_tool_code_accepts_valid_python(self, forge):
        """validate_tool_code() accepts syntactically valid Python."""
        result = forge.validate_tool_code("def execute():\n    return 42")
        assert result.get("valid") is True

    def test_validate_tool_code_rejects_syntax_error(self, forge):
        """validate_tool_code() rejects broken Python."""
        result = forge.validate_tool_code("def execute(:\n    return 42")
        assert result.get("valid") is False

    def test_create_tool_calls_prompt_manager_and_lists(
        self, forge, mock_router, mock_prompt_manager
    ):
        """create_tool() calls prompt_manager; list_tools() returns a list."""
        mock_router.route_request.return_value = ("phi3", {})
        mock_router.call_model.return_value = (
            "```python\ndef execute():\n    return 42\n```"
        )
        mock_prompt_manager.get_prompt_raw.return_value = {
            "name": "forge_code_generation", "template": "gen"
        }
        mock_prompt_manager.get_prompt.return_value = {
            "prompt": "generate", "system_prompt": "sys"
        }
        forge.create_tool("integration_tool", "test tool")
        mock_prompt_manager.get_prompt.assert_called()
        assert isinstance(forge.list_tools(), list)
