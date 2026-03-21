"""
Shared pytest fixtures for all AAIA module tests.
Every test file in packages/tests/ can use these fixtures automatically.
"""
import sys
import json
import sqlite3
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock

# Make modules importable from every test file
sys.path.insert(0, str(Path(__file__).parent.parent))


# ---------------------------------------------------------------------------
# Database fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def test_db(tmp_path):
    """
    Returns a path to a fresh, empty SQLite database file.
    DatabaseManager will run all 16 migrations on first use, producing
    the exact same schema as production. Automatically deleted after the test.
    """
    return str(tmp_path / "test_aaia.db")


# ---------------------------------------------------------------------------
# Scribe fixture (real Scribe backed by test_db)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_scribe(test_db):
    """
    A real Scribe instance backed by the test database.
    Use this wherever a module writes to action_log.
    """
    from modules.scribe import Scribe
    return Scribe(db_path=test_db)


# ---------------------------------------------------------------------------
# Economics fixture (real EconomicManager backed by test_db)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_economics(mock_scribe):
    """
    A real EconomicManager backed by mock_scribe (which uses test_db).
    """
    from modules.economics import EconomicManager
    return EconomicManager(scribe=mock_scribe)


# ---------------------------------------------------------------------------
# Event bus fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_event_bus():
    """
    A Mock EventBus that records every publish() call.
    Use bus.publish.call_args_list to assert events were emitted.
    """
    bus = Mock()
    bus.published_events = []

    def _record(event):
        bus.published_events.append(event)

    bus.publish.side_effect = _record
    return bus


# ---------------------------------------------------------------------------
# Router fixture (mock — never makes real LLM calls)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_router():
    """
    A Mock ModelRouter that returns a predictable string response.
    Override the response with: mock_router.generate.return_value = "custom"
    """
    router = Mock()
    router.generate.return_value = "mock LLM response"
    router.call_model.return_value = "mock LLM response"
    router.route_request.return_value = Mock()
    router.select_provider.return_value = "ollama"
    return router


# ---------------------------------------------------------------------------
# PromptManager fixture (mock — returns minimal template data)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_prompt_manager():
    """
    A Mock PromptManager that returns a minimal prompt for any name.
    Override with: mock_prompt_manager.get_prompt.return_value = {...}
    """
    pm = Mock()
    pm.get_prompt.return_value = {
        "prompt": "test prompt text",
        "system_prompt": "test system prompt",
        "model_preferences": {"task_type": "general", "complexity": "low"}
    }
    pm.get_prompt_raw.return_value = {
        "name": "test",
        "template": "test prompt text",
        "model_preferences": {"task_type": "general", "complexity": "low"}
    }
    pm.list_prompts.return_value = []
    return pm


# ---------------------------------------------------------------------------
# Container fixture (mock DI container)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_container(mock_scribe, mock_economics, mock_router,
                   mock_prompt_manager, mock_event_bus):
    """
    A Mock DI Container with all common services pre-registered.
    """
    container = Mock()
    service_map = {
        "Scribe": mock_scribe,
        "EconomicManager": mock_economics,
        "ModelRouter": mock_router,
        "PromptManager": mock_prompt_manager,
        "EventBus": mock_event_bus,
    }

    def _get(name):
        return service_map.get(name, Mock())

    container.get.side_effect = _get
    return container
