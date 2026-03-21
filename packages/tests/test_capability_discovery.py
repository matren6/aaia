"""
Unit tests for CapabilityDiscovery (packages/modules/capability_discovery.py)
"""
import sys
import sqlite3
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_save_and_load_capability(mock_scribe, mock_router, mock_prompt_manager, test_db):
    from modules.capability_discovery import CapabilityDiscovery
    from unittest.mock import Mock
    forge = Mock()
    cd = CapabilityDiscovery(scribe=mock_scribe, router=mock_router, forge=forge, prompt_manager=mock_prompt_manager)

    cap = {'name': 'testcap', 'description': 'desc', 'value': 5, 'complexity': 3, 'dependencies': [], 'status': 'discovered'}
    cd.save_capability(cap)

    # Should be retrievable
    undeveloped = cd.get_undeveloped_capabilities()
    assert isinstance(undeveloped, list)

    # load_capability_knowledge should include the saved capability
    assert 'testcap' in cd.known_capabilities or any(c.get('name') == 'testcap' for c in undeveloped)
