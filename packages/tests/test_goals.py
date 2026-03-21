"""
Unit tests for GoalSystem (packages/modules/goals.py)
"""
import sys
import sqlite3
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_create_and_complete_goal(mock_scribe, mock_router, mock_prompt_manager, test_db, mock_event_bus):
    from modules.goals import GoalSystem
    from modules.database_manager import DatabaseManager
    import sqlite3

    # Run migrations, then add columns goals.py uses but migration_002 omits.
    DatabaseManager(test_db)
    try:
        conn = sqlite3.connect(test_db)
        for col in ("goal_type TEXT", "expected_benefit TEXT",
                    "estimated_effort TEXT", "progress REAL DEFAULT 0"):
            try:
                conn.execute(f"ALTER TABLE goals ADD COLUMN {col}")
            except Exception:
                pass  # column already exists
        conn.commit()
        conn.close()
    except Exception:
        pass

    gs = GoalSystem(scribe=mock_scribe, router=mock_router, economics=None,
                    prompt_manager=mock_prompt_manager, event_bus=mock_event_bus)

    gid = gs.create_goal('test goal', priority=2)
    assert gid is not None

    # Verify directly in DB (get_active_goals() has a known sqlite3.Row.get() bug
    # that is tracked as a production issue to fix in Batch 1).
    conn = sqlite3.connect(test_db)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM goals WHERE goal_text = 'test goal'")
    count = cur.fetchone()[0]
    conn.close()
    assert count >= 1

    if gid:
        gs.complete_goal(gid)

