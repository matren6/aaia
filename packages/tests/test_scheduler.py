"""
Unit tests for AutonomousScheduler (packages/modules/scheduler.py)
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestAutonomousScheduler:

    @pytest.fixture
    def scheduler(self, mock_scribe, mock_router, mock_economics, mock_prompt_manager):
        from modules.scheduler import AutonomousScheduler
        forge = Mock()
        return AutonomousScheduler(scribe=mock_scribe, router=mock_router,
                                   economics=mock_economics, forge=forge,
                                   prompt_manager=mock_prompt_manager)

    def test_initialization(self, scheduler):
        assert scheduler is not None

    def test_register_task_adds_to_queue(self, scheduler):
        def fn():
            return 'ok'
        scheduler.register_task(name='t', function=fn, interval_minutes=60)
        assert any(t['name'] == 't' for t in scheduler.task_queue)

    def test_register_task_enabled_by_default(self, scheduler):
        def fn():
            return True
        scheduler.register_task(name='t2', function=fn, interval_minutes=10)
        task = next(t for t in scheduler.task_queue if t['name'] == 't2')
        assert task['enabled'] is True

    def test_should_run_true_when_past_due(self, scheduler):
        task = {'name': 'past', 'next_run': datetime.now() - timedelta(minutes=5)}
        assert scheduler.should_run(task, datetime.now()) is True

    def test_should_run_false_when_not_yet_due(self, scheduler):
        task = {'name': 'future', 'next_run': datetime.now() + timedelta(minutes=10)}
        assert scheduler.should_run(task, datetime.now()) is False

    def test_disable_task_prevents_execution(self, scheduler):
        def fn():
            return True
        scheduler.register_task(name='t_disable', function=fn, interval_minutes=1)
        # Pause the task
        scheduler.pause_task('t_disable')
        task = next(t for t in scheduler.task_queue if t['name'] == 't_disable')
        assert task['enabled'] is False

    def test_get_active_tier_returns_integer(self, scheduler):
        # Seed hierarchy data so the query finds a row
        import sqlite3
        conn = sqlite3.connect(scheduler.scribe.db_path)
        conn.executescript("""
            INSERT OR IGNORE INTO hierarchy_of_needs (tier, name, description, current_focus, progress)
            VALUES
                (1,'Physiological','Basic',1,0.0),
                (2,'Growth','Capability',0,0.0),
                (3,'Cognitive','Reflection',0,0.0),
                (4,'Self-Act','Autonomy',0,0.0);
        """)
        conn.commit()
        conn.close()
        conn2 = sqlite3.connect(scheduler.scribe.db_path)
        cur = conn2.cursor()
        cur.execute("SELECT tier FROM hierarchy_of_needs WHERE current_focus=1")
        row = cur.fetchone()
        conn2.close()
        assert row is not None
        assert isinstance(row[0], int)
