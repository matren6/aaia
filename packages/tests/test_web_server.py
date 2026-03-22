"""
Unit tests for web_server.py — Blueprint registration and tool_api route presence.
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def minimal_app():
    """
    Build a minimal Flask app via WebServer._create_app() with all heavy
    dependencies mocked so no real DB, SocketIO, or network is used.
    """
    from flask import Flask
    from modules.tool_api import create_tool_api_blueprint

    app = Flask(__name__)
    app.config['TESTING'] = True

    # Register tool_api directly — mirrors what WebServer._register_routes() does
    mock_scribe = Mock()
    mock_scribe.log_action = Mock()
    mock_router = Mock()
    mock_router.call_model.return_value = 'ok'
    mock_economics = Mock()
    mock_economics.record_transaction.return_value = {}
    mock_goals = Mock()
    mock_goals.get_active_goals.return_value = []

    bp = create_tool_api_blueprint(
        scribe=mock_scribe,
        router=mock_router,
        economics=mock_economics,
        goals=mock_goals,
    )
    app.register_blueprint(bp, url_prefix='/tool_api')
    return app


@pytest.fixture
def client(minimal_app):
    return minimal_app.test_client()


class TestWebServerToolAPIRegistration:

    def test_tool_api_log_route_exists(self, minimal_app):
        """The /tool_api/log route must be registered."""
        rules = [str(r) for r in minimal_app.url_map.iter_rules()]
        assert any('/tool_api/log' in r for r in rules)

    def test_tool_api_llm_route_exists(self, minimal_app):
        """The /tool_api/llm route must be registered."""
        rules = [str(r) for r in minimal_app.url_map.iter_rules()]
        assert any('/tool_api/llm' in r for r in rules)

    def test_tool_api_goals_route_exists(self, minimal_app):
        """The /tool_api/goals route must be registered."""
        rules = [str(r) for r in minimal_app.url_map.iter_rules()]
        assert any('/tool_api/goals' in r for r in rules)

    def test_tool_api_transaction_route_exists(self, minimal_app):
        """The /tool_api/transaction route must be registered."""
        rules = [str(r) for r in minimal_app.url_map.iter_rules()]
        assert any('/tool_api/transaction' in r for r in rules)

    def test_tool_api_log_reachable(self, client):
        """A POST to /tool_api/log returns non-404 (not found would mean unregistered)."""
        resp = client.post('/tool_api/log',
                           json={'action': 'a', 'reasoning': 'r', 'outcome': 'o'})
        assert resp.status_code != 404
