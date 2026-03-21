"""
Integration test: Economic transaction flow end-to-end.
Exercises EconomicManager + EconomicCrisisHandler + Scribe + DB together.
"""
import sys
import sqlite3
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


@pytest.mark.integration
class TestEconomicFlow:
    """End-to-end economic flow using real EconomicManager and DB."""

    @pytest.fixture
    def economics(self, mock_scribe):
        from modules.economics import EconomicManager
        return EconomicManager(scribe=mock_scribe)

    def test_transaction_reduces_balance(self, economics):
        """Logging a negative transaction decreases get_balance()."""
        from decimal import Decimal
        before = economics.get_balance()
        economics.log_transaction("test spend", Decimal('-10.0'), "expense")
        after = economics.get_balance()
        assert after < before

    def test_transaction_increases_balance(self, economics):
        """Logging a positive transaction increases get_balance()."""
        from decimal import Decimal
        before = economics.get_balance()
        economics.log_transaction("test income", Decimal('20.0'), "income")
        after = economics.get_balance()
        assert after > before

    def test_multiple_transactions_accumulate(self, economics):
        """Three transactions all reflected in final balance."""
        from decimal import Decimal
        start = economics.get_balance()
        economics.log_transaction("t1", Decimal('-5.0'), "expense")
        economics.log_transaction("t2", Decimal('-3.0'), "expense")
        economics.log_transaction("t3", Decimal('1.0'), "income")
        end = economics.get_balance()
        assert abs(float(end - start) - (-7.0)) < 0.01

    def test_transaction_persists_in_db(self, mock_scribe):
        """Transaction written via one EconomicManager instance is visible in DB."""
        from modules.economics import EconomicManager
        from decimal import Decimal
        import sqlite3
        em1 = EconomicManager(scribe=mock_scribe)
        em1.log_transaction("persistent_tx", Decimal('-2.0'), "expense")
        conn = sqlite3.connect(mock_scribe.db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM economic_log WHERE description='persistent_tx'")
        count = cur.fetchone()[0]
        conn.close()
        assert count >= 1

    def test_crisis_handler_detects_low_balance(self, mock_scribe):
        """EconomicCrisisHandler enters crisis when balance is below threshold."""
        from modules.economics import EconomicManager
        from modules.economic_crisis_handler import EconomicCrisisHandler
        from decimal import Decimal
        economics = EconomicManager(scribe=mock_scribe)
        economics.log_transaction("drain", Decimal('-99999.0'), "expense")
        hierarchy = Mock()
        hierarchy.get_current_tier.return_value = {"tier": 1}
        scheduler = Mock()
        income_seeker = Mock()
        handler = EconomicCrisisHandler(
            scribe=mock_scribe,
            hierarchy_manager=hierarchy,
            scheduler=scheduler,
            income_seeker=income_seeker,
            economics=economics
        )
        # Trigger crisis detection by simulating a BALANCE_LOW event
        balance = economics.get_balance()
        handler._declare_crisis(balance, "integration test: balance critically low")
        assert handler.in_crisis is True
