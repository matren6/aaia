"""
Unit tests for settings (packages/modules/settings.py)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_system_config_defaults():
    from modules.settings import SystemConfig
    cfg = SystemConfig.default()
    assert hasattr(cfg, 'database')
    assert hasattr(cfg, 'llm')
    assert cfg.database.path is not None
