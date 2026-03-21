"""
Unit tests for IncomeSeeker (packages/modules/income_seeker.py)
"""
import sys
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_evaluate_and_propose(mock_scribe, mock_router, mock_prompt_manager):
    from modules.income_seeker import IncomeSeeker
    econ = Mock()
    econ.get_pending_opportunities.return_value = []
    econ.get_latest_profitability_report.return_value = {'is_profitable': True, 'net_profit': 10}
    econ.record_income_opportunity.return_value = 1

    goals = Mock()
    isr = IncomeSeeker(economics=econ, prompt_manager=mock_prompt_manager, router=mock_router, scribe=mock_scribe, goals_manager=goals)

    # identify_opportunities should run without exceptions
    res = isr.identify_opportunities()
    assert isinstance(res, list)

    # evaluate_opportunity default behavior
    score, reasoning = isr.evaluate_opportunity({'desc':'x'})
    assert isinstance(score, float)

    # propose_income_task when none
    prop = isr.propose_income_task()
    assert isinstance(prop, dict)

