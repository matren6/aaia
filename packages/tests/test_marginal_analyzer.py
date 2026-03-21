"""
Unit tests for MarginalAnalyzer (packages/modules/marginal_analyzer.py)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_analyze_selects_provider(mock_scribe, test_db):
    from modules.marginal_analyzer import MarginalAnalyzer
    ma = MarginalAnalyzer(db_path=test_db, scribe=mock_scribe, economics_manager=None)
    provider, analysis = ma.analyze(['ollama','openai'], task_type='general', complexity='low')
    assert provider in ['ollama','openai']
    assert isinstance(analysis, dict)
