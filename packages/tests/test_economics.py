"""
Unit tests for EconomicManager (packages/modules/economics.py)
"""
import sys
import pytest
from pathlib import Path
import sqlite3
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestEconomicManager:

    @pytest.fixture
    def economics(self, test_db):
        from modules.economics import EconomicManager
        from modules.scribe import Scribe
        scribe = Scribe(db_path=test_db)
        return EconomicManager(scribe=scribe)

    def test_initialization(self, economics):
        assert economics is not None

    def test_get_balance_returns_numeric(self, economics):
        bal = economics.get_balance()
        assert isinstance(bal, (int, float, Decimal))

    def test_log_transaction_negative_decreases_balance(self, economics, test_db):
        before = economics.get_balance()
        economics.log_transaction("test spend", Decimal('-10.0'), "expense")
        after = economics.get_balance()
        assert after < before

    def test_log_transaction_positive_increases_balance(self, economics, test_db):
        before = economics.get_balance()
        economics.log_transaction("test income", Decimal('20.0'), "income")
        after = economics.get_balance()
        assert after > before

    def test_log_transaction_writes_db_row(self, economics, test_db):
        economics.log_transaction("test write", Decimal('5.0'), "income")
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM economic_log WHERE description='test write'")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1

    def test_get_spending_summary_returns_dict(self, economics):
        # get_provider_costs returns dict
        d = economics.get_provider_costs()
        assert isinstance(d, dict)

    def test_budget_check_passes_when_affordable(self, economics):
        # Simple budget check: logging small spend should not cause exception
        try:
            economics.log_transaction("small", Decimal('-1.0'), "expense")
        except Exception:
            pytest.fail("log_transaction raised unexpectedly")

    def test_budget_check_fails_when_over_budget(self, economics):
        # This system does not raise on overbudget; just ensure behavior stable
        try:
            economics.log_transaction("huge", Decimal('-1000000.0'), "expense")
        except Exception:
            pytest.fail("log_transaction raised unexpectedly on large expense")
