"""
Unit tests for DialogueManager (packages/modules/dialogue.py)
"""
import sys
import pytest
from pathlib import Path
import sqlite3

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestDialogueManager:

    @pytest.fixture
    def dialogue(self, mock_scribe, mock_router, mock_prompt_manager, test_db, mock_event_bus):
        from modules.dialogue import DialogueManager
        dm = DialogueManager(scribe=mock_scribe, router=mock_router,
                             prompt_manager=mock_prompt_manager, event_bus=mock_event_bus)
        return dm

    def test_initialization(self, dialogue):
        assert dialogue is not None

    def test_is_significant_action_true_for_complex_command(self, dialogue):
        long_command = "deploy new version to production servers immediately with zero downtime"
        assert dialogue.is_significant_action(long_command) is True

    def test_is_significant_action_false_for_trivial_command(self, dialogue):
        assert dialogue.is_significant_action("help") is False
        assert dialogue.is_significant_action("status") is False

    def test_detect_urgency_keywords_finds_urgent(self, dialogue):
        lvl, reason, skip = dialogue.check_urgency("emergency: database down")
        assert lvl in ("critical", "high")

    def test_detect_urgency_keywords_ignores_normal(self, dialogue):
        lvl, reason, skip = dialogue.check_urgency("please list my tasks for today")
        assert lvl in ("low", "medium")

    def test_check_urgency_returns_bool(self, dialogue):
        lvl, reason, skip = dialogue.check_urgency("help")
        assert isinstance(skip, bool)

    def test_structured_argument_returns_tuple(self, dialogue, mock_router, mock_prompt_manager):
        # Make router.generate return a structured response
        mock_router.generate.return_value = "UNDERSTANDING: do something\nRISKS:\n - risk1\nALTERNATIVES:\n - alt1"
        res = dialogue.structured_argument("do something")
        assert isinstance(res, tuple)
        assert len(res) == 3

    def test_create_pending_dialogue_writes_to_db(self, dialogue, test_db, mock_scribe):
        # Ensure pending_dialogues table exists in test DB
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.executescript('''
            CREATE TABLE IF NOT EXISTS pending_dialogues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                command TEXT,
                understanding TEXT,
                risks TEXT,
                alternatives TEXT,
                context TEXT,
                status TEXT,
                master_response TEXT,
                master_decision TEXT,
                final_command TEXT,
                responded_at DATETIME
            );
        ''')
        conn.commit()
        conn.close()

        understanding = "understood"
        risks = ["r1"]
        alts = ["a1"]
        dialogue_id = dialogue.create_pending_dialogue("do it", understanding, risks, alts)
        # Verify row exists
        conn = sqlite3.connect(test_db)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM pending_dialogues WHERE id = ?", (dialogue_id,))
        count = cur.fetchone()[0]
        conn.close()
        assert count == 1
