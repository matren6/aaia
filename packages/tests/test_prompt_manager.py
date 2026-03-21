"""
Unit tests for PromptManager (packages/modules/prompt_manager.py)
"""
import sys
from pathlib import Path
import pytest
import json

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_create_and_get_prompt(tmp_path):
    from modules.prompt_manager import PromptManager
    prompts_dir = tmp_path / "prompts"
    pm = PromptManager(str(prompts_dir))

    assert pm.create_prompt('p1', 'Hello {greeting}', description='test') is True
    data = pm.get_prompt('p1', greeting='world')
    assert 'Hello world' in data['prompt']

    raw = pm.get_prompt_raw('p1')
    assert raw['name'] == 'p1'

    listed = pm.list_prompts()
    assert any(p['name'] == 'p1' for p in listed)

    # Update prompt
    pm.update_prompt('p1', {'template': 'Hi {greeting}'})
    data2 = pm.get_prompt('p1', greeting='you')
    assert 'Hi you' in data2['prompt']

    # Delete
    assert pm.delete_prompt('p1') is True
    with pytest.raises(ValueError):
        pm.get_prompt_raw('p1')
