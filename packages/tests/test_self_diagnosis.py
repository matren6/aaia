"""
Unit tests for SelfDiagnosis (packages/modules/self_diagnosis.py)
"""
import sys
import sqlite3
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_perform_full_diagnosis(mock_scribe, mock_router, mock_prompt_manager, test_db):
    from modules.self_diagnosis import SelfDiagnosis
    from unittest.mock import Mock
    forge = Mock()
    forge.list_tools.return_value = []          # len() must work
    forge.get_tool_performance.return_value = []
    sd = SelfDiagnosis(scribe=mock_scribe, router=mock_router, forge=forge, prompt_manager=mock_prompt_manager)

    res = sd.perform_full_diagnosis()
    assert isinstance(res, dict)
    assert 'modules' in res
    assert 'performance' in res

