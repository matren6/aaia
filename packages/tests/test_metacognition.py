"""
Unit tests for MetaCognition (packages/modules/metacognition.py)
"""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_collect_metrics_and_snapshot(mock_scribe, mock_router, mock_prompt_manager, mock_event_bus):
    from modules.metacognition import MetaCognition
    mc = MetaCognition(scribe=mock_scribe, router=mock_router, event_bus=mock_event_bus, prompt_manager=mock_prompt_manager)
    metrics = mc.collect_current_metrics()
    assert isinstance(metrics, dict)
    snap = mc.record_performance_snapshot(metrics)
    assert isinstance(snap, dict)
    perf = mc.get_performance_metrics()
    assert isinstance(perf, dict)
