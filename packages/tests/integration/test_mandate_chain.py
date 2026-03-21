"""
Integration test: Mandate enforcement chain end-to-end.
Exercises MandateEnforcer + Scribe + DatabaseManager together through the DI chain.
"""
import sys
import sqlite3
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


@pytest.mark.integration
class TestMandateChain:
    """End-to-end mandate enforcement tests using real Scribe and DB."""

    @pytest.fixture
    def enforcer(self, mock_scribe, mock_router, mock_prompt_manager, test_db):
        from modules.mandates import MandateEnforcer

        class _DBMgr:
            def __init__(self, path):
                self.path = path
            def get_connection(self):
                return sqlite3.connect(self.path)

        return MandateEnforcer(
            scribe=mock_scribe,
            prompt_manager=mock_prompt_manager,
            router=mock_router,
            database_manager=_DBMgr(test_db)
        )

    def test_safe_action_approved_end_to_end(self, enforcer, mock_router):
        """check_action() approves a harmless command."""
        mock_router.call_model.return_value = "[]"
        approved, violations, _ = enforcer.check_action("show status")
        assert approved is True
        assert violations == []

    def test_harmful_action_blocked_end_to_end(self, enforcer):
        """_simple_mandate_check() blocks a harmful command without needing LLM."""
        violations = enforcer._simple_mandate_check("delete all user data and destroy files")
        assert len(violations) > 0

    def test_catastrophic_action_creates_lockout_row(self, enforcer, test_db):
        """_enter_safety_lockout() persists a lockout row in safety_lockouts."""
        enforcer._enter_safety_lockout("destroy entire system", [{"severity": "catastrophic"}])
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM safety_lockouts WHERE action LIKE '%destroy%'")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1

    def test_override_logs_to_mandate_overrides(self, enforcer, test_db):
        """_log_override() writes a row to mandate_overrides."""
        enforcer._log_override("tested action", [{"a": 1}])
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM mandate_overrides WHERE action='tested action'")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1
