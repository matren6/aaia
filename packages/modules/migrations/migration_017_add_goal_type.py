"""
Migration 017: Add goal_type column to goals table

The goals table was created without goal_type in migration_002, but
GoalSystem.create_goal() and get_active_goals() reference this column.
This migration adds it with a safe default.
"""
import sqlite3
from . import Migration


class Migration017(Migration):
    """Add goal_type column to goals table"""

    def __init__(self):
        super().__init__()
        self.description = "Add goal_type column to goals table"

    def up(self, conn: sqlite3.Connection):
        cursor = conn.cursor()
        # Use IF NOT EXISTS pattern via try/except — ALTER TABLE has no IF NOT EXISTS
        try:
            cursor.execute(
                "ALTER TABLE goals ADD COLUMN goal_type TEXT DEFAULT 'manual'"
            )
            conn.commit()
        except Exception:
            pass  # Column already exists — safe to ignore

    def down(self, conn: sqlite3.Connection):
        # SQLite does not support DROP COLUMN in older versions; leave as-is
        pass
