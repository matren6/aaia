"""Unit tests for VectorMemory (packages/modules/vector_memory.py)"""
import sys
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def vm(tmp_path):
    from modules.vector_memory import VectorMemory
    return VectorMemory(persist_directory=str(tmp_path / "chroma"))


class TestVectorMemory:

    def test_initialization(self, vm):
        assert vm is not None

    def test_index_and_query_action(self, vm):
        """index_action() + query('actions') returns the indexed item."""
        vm.index_action(
            action="fix error handling in parser",
            reasoning="exceptions were uncaught",
            outcome="resolved",
            timestamp="2025-01-01T00:00:00"
        )
        results = vm.query("error handling", "actions", n_results=1)
        assert isinstance(results, list)
        assert len(results) == 1
        assert "error" in results[0].get("action", "").lower() or \
               "error" in results[0].get("document", "").lower()

    def test_index_and_query_trait(self, vm):
        """index_trait() + query('traits') returns the indexed trait."""
        vm.index_trait(
            trait_name="communication_style",
            trait_value="concise",
            confidence=0.8
        )
        results = vm.query("communication concise", "traits", n_results=1)
        assert isinstance(results, list)
        assert len(results) >= 1

    def test_index_and_query_lesson(self, vm):
        """index_lesson() + query('lessons') returns the indexed lesson."""
        vm.index_lesson(
            lesson_text="always add error handling to subprocess calls",
            cycle_id="cycle_001"
        )
        results = vm.query("subprocess error", "lessons", n_results=1)
        assert isinstance(results, list)
        assert len(results) >= 1

    def test_index_and_query_dialogue(self, vm):
        """index_dialogue() + query('dialogues') returns the indexed dialogue."""
        vm.index_dialogue(
            command="show system status",
            understanding="user wants health overview",
            risks="none",
            alternatives="show logs"
        )
        results = vm.query("system health status", "dialogues", n_results=1)
        assert isinstance(results, list)
        assert len(results) >= 1

    def test_query_unknown_collection_returns_empty(self, vm):
        """query() for a non-existent collection returns empty list."""
        results = vm.query("test", "nonexistent_collection", n_results=5)
        assert results == []

    def test_query_empty_collection_returns_empty(self, vm):
        """query() on empty collection returns empty list (no crash)."""
        results = vm.query("something", "actions", n_results=5)
        assert isinstance(results, list)
        assert len(results) == 0

    def test_semantic_similarity(self, vm):
        """query() finds semantically related items without exact keyword match."""
        vm.index_action(
            action="improve exception handling in HTTP client",
            reasoning="network errors were crashing the system",
            outcome="added try/except",
            timestamp="2025-01-01T00:00:00"
        )
        results = vm.query("make the code safer from network failures", "actions", n_results=1)
        assert len(results) >= 1

    def test_persistence_across_instances(self, tmp_path):
        """Data indexed in one VectorMemory instance is readable by another."""
        from modules.vector_memory import VectorMemory
        persist_dir = str(tmp_path / "chroma")
        vm1 = VectorMemory(persist_directory=persist_dir)
        vm1.index_action(
            action="persistent action test",
            reasoning="testing persistence",
            outcome="ok",
            timestamp="2025-01-01T00:00:00"
        )
        vm2 = VectorMemory(persist_directory=persist_dir)
        results = vm2.query("persistent action", "actions", n_results=1)
        assert len(results) >= 1
