"""
Unit tests for DatabaseManager (packages/modules/database_manager.py)
"""
import sys
import pytest
from pathlib import Path
import sqlite3

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestDatabaseManager:

    def test_initialization_creates_file(self, tmp_path):
        from modules.database_manager import DatabaseManager
        db_path = str(tmp_path / "dm_test.db")
        dm = DatabaseManager(db_path)
        assert Path(db_path).exists()
        dm.close()

    def test_execute_returns_result(self, tmp_path):
        from modules.database_manager import DatabaseManager
        db_path = str(tmp_path / "dm_test2.db")
        dm = DatabaseManager(db_path)
        cur = dm.execute("SELECT 1")
        assert cur is not None
        dm.close()

    def test_execute_creates_table(self, tmp_path):
        from modules.database_manager import DatabaseManager
        db_path = str(tmp_path / "dm_test3.db")
        dm = DatabaseManager(db_path)
        dm.execute("CREATE TABLE t (id INTEGER)")
        rows = dm.query("SELECT name FROM sqlite_master WHERE type='table' AND name='t'")
        assert len(rows) == 1
        dm.close()

    def test_transaction_commit(self, tmp_path):
        from modules.database_manager import DatabaseManager
        db_path = str(tmp_path / "dm_test4.db")
        dm = DatabaseManager(db_path)
        dm.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v INTEGER)")
        with dm.transaction() as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO t (v) VALUES (?)", (5,))
        rows = dm.query("SELECT COUNT(*) as c FROM t")
        assert rows[0][0] == 1
        dm.close()

    def test_get_connection_returns_connection(self, tmp_path):
        from modules.database_manager import DatabaseManager
        db_path = str(tmp_path / "dm_test5.db")
        dm = DatabaseManager(db_path)
        with dm.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT sqlite_version()")
            row = cur.fetchone()
            assert row is not None
        dm.close()

    def test_execute_with_params(self, tmp_path):
        from modules.database_manager import DatabaseManager
        db_path = str(tmp_path / "dm_test6.db")
        dm = DatabaseManager(db_path)
        dm.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v INTEGER)")
        dm.execute("INSERT INTO t (v) VALUES (?)", (7,))
        rows = dm.query("SELECT v FROM t WHERE v=?", (7,))
        assert len(rows) == 1
        dm.close()
