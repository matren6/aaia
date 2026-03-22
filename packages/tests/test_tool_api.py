"""
Unit tests for ToolAPI Flask Blueprint (packages/modules/tool_api.py)
Tests use Flask's built-in test client — no real HTTP server is started.
"""
import sys
import json
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def services(mock_scribe, mock_router, mock_prompt_manager):
    """Build mock service instances for the Blueprint."""
    economics = Mock()
    economics.record_transaction.return_value = {'id': 1, 'amount': 10.0}

    goals = Mock()
    goals.get_active_goals.return_value = [
        {'id': 1, 'goal_text': 'increase revenue', 'priority': 1}
    ]

    mock_router.generate.return_value = 'mocked LLM response'
    mock_router.call_model.return_value = 'mocked LLM response'

    return {
        'scribe': mock_scribe,
        'router': mock_router,
        'economics': economics,
        'goals': goals,
    }


@pytest.fixture
def app(services):
    """Flask test app with the tool_api Blueprint registered."""
    from flask import Flask
    from modules.tool_api import create_tool_api_blueprint

    flask_app = Flask(__name__)
    flask_app.config['TESTING'] = True

    bp = create_tool_api_blueprint(
        scribe=services['scribe'],
        router=services['router'],
        economics=services['economics'],
        goals=services['goals'],
    )
    flask_app.register_blueprint(bp, url_prefix='/tool_api')
    return flask_app


@pytest.fixture
def client(app):
    return app.test_client()


class TestToolAPIBlueprint:

    # ------------------------------------------------------------------
    # POST /tool_api/log
    # ------------------------------------------------------------------

    def test_post_log_returns_200(self, client):
        """POST /log with valid payload returns 200."""
        resp = client.post('/tool_api/log', json={
            'action': 'test action',
            'reasoning': 'test reasoning',
            'outcome': 'ok'
        })
        assert resp.status_code == 200

    def test_post_log_writes_to_action_log(self, client, services, test_db):
        """POST /log writes the entry to action_log via Scribe."""
        client.post('/tool_api/log', json={
            'action': 'tool logged action',
            'reasoning': 'r',
            'outcome': 'done'
        })
        import sqlite3
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM action_log WHERE action = 'tool logged action'"
        )
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1

    def test_post_log_missing_action_returns_400(self, client):
        """POST /log with missing required field returns 400."""
        resp = client.post('/tool_api/log', json={'reasoning': 'r'})
        assert resp.status_code == 400

    def test_post_log_returns_json(self, client):
        """POST /log response is JSON."""
        resp = client.post('/tool_api/log', json={
            'action': 'a', 'reasoning': 'r', 'outcome': 'o'
        })
        data = resp.get_json()
        assert isinstance(data, dict)
        assert 'status' in data

    # ------------------------------------------------------------------
    # POST /tool_api/llm
    # ------------------------------------------------------------------

    def test_post_llm_returns_200(self, client):
        """POST /llm with valid payload returns 200."""
        resp = client.post('/tool_api/llm', json={
            'prompt': 'hello',
            'system_prompt': 'be concise',
            'task_type': 'general'
        })
        assert resp.status_code == 200

    def test_post_llm_returns_response_field(self, client):
        """POST /llm response contains a 'response' field."""
        resp = client.post('/tool_api/llm', json={'prompt': 'hello'})
        data = resp.get_json()
        assert 'response' in data

    def test_post_llm_missing_prompt_returns_400(self, client):
        """POST /llm with no prompt returns 400."""
        resp = client.post('/tool_api/llm', json={'system_prompt': 'sys'})
        assert resp.status_code == 400

    # ------------------------------------------------------------------
    # GET /tool_api/goals
    # ------------------------------------------------------------------

    def test_get_goals_returns_200(self, client):
        """GET /goals returns 200."""
        resp = client.get('/tool_api/goals')
        assert resp.status_code == 200

    def test_get_goals_returns_list(self, client):
        """GET /goals body is a JSON list."""
        resp = client.get('/tool_api/goals')
        data = resp.get_json()
        assert isinstance(data, list)

    def test_get_goals_contains_goal_text(self, client):
        """GET /goals each item has a goal_text field."""
        resp = client.get('/tool_api/goals')
        data = resp.get_json()
        assert len(data) >= 1
        assert 'goal_text' in data[0]

    # ------------------------------------------------------------------
    # POST /tool_api/transaction
    # ------------------------------------------------------------------

    def test_post_transaction_returns_200(self, client):
        """POST /transaction with valid payload returns 200."""
        resp = client.post('/tool_api/transaction', json={
            'description': 'earned $10',
            'amount': 10.0
        })
        assert resp.status_code == 200

    def test_post_transaction_missing_amount_returns_400(self, client):
        """POST /transaction without amount returns 400."""
        resp = client.post('/tool_api/transaction', json={
            'description': 'missing amount'
        })
        assert resp.status_code == 400

    def test_post_transaction_returns_json(self, client):
        """POST /transaction response is valid JSON with status."""
        resp = client.post('/tool_api/transaction', json={
            'description': 'earned', 'amount': 5.0
        })
        data = resp.get_json()
        assert isinstance(data, dict)
        assert 'status' in data

    # ------------------------------------------------------------------
    # Localhost-only: ensure blueprint is bound correctly
    # ------------------------------------------------------------------

    def test_blueprint_url_prefix(self, app):
        """Blueprint is registered under /tool_api/ prefix."""
        rules = [str(r) for r in app.url_map.iter_rules()]
        assert any('/tool_api' in r for r in rules)
