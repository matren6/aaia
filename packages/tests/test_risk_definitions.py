"""
Unit tests for risk_definitions (packages/modules/risk_definitions.py)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_risk_helpers():
    from modules.risk_definitions import is_catastrophic_risk, get_risk_category, format_catastrophic_warning, get_risk_assessment_summary

    v = [{'severity':'catastrophic','description':'rm -rf /'}]
    assert is_catastrophic_risk(v) is True
    cat = get_risk_category({'description':'rm -rf /'})
    assert cat == 'data_destruction'
    warn = format_catastrophic_warning(v)
    assert 'CATASTROPHIC' in warn
    summary = get_risk_assessment_summary(v)
    assert summary['is_catastrophic'] is True
