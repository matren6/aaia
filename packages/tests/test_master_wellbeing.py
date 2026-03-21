"""
Unit tests for MasterWellBeingMonitor (packages/modules/master_wellbeing.py)
"""
import sys
import sqlite3
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_assess_wellbeing_insufficient_data(mock_scribe, mock_prompt_manager, mock_router, test_db):
    from modules.master_wellbeing import MasterWellBeingMonitor
    from modules.database_manager import DatabaseManager
    from modules.master_model import MasterModelManager

    dbm = DatabaseManager(test_db)
    # Ensure master_interactions table exists
    conn = sqlite3.connect(test_db)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS master_interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            interaction_type TEXT,
            user_input TEXT,
            system_response TEXT,
            intent_detected TEXT,
            success INTEGER,
            notes TEXT
        );
    ''')
    conn.commit()
    conn.close()

    mmm = MasterModelManager(scribe=mock_scribe, database_manager=dbm, prompt_manager=mock_prompt_manager, router=mock_router)
    mw = MasterWellBeingMonitor(scribe=mock_scribe, database_manager=dbm, master_model_manager=mmm, prompt_manager=mock_prompt_manager, router=mock_router)

    res = mw.assess_wellbeing(days=1)
    assert isinstance(res, dict)
    assert res.get('status') == 'insufficient_data'
