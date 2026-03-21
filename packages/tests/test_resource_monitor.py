"""
Unit tests for ResourceMonitor (packages/modules/resource_monitor.py)
"""
import sys
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_get_current_usage(mock_scribe):
    from modules.resource_monitor import ResourceMonitor
    econ = Mock()
    cfg = None
    rm = ResourceMonitor(economic_manager=econ, scribe=mock_scribe, config=None)
    usage = rm.get_current_usage()
    assert isinstance(usage, dict)
    assert 'cpu_percent' in usage
