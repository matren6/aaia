"""
VectorMemory — ChromaDB-backed semantic memory for AAIA.

Four collections:
  actions   — past Scribe.log_action() entries
  traits    — master personality traits from MasterModelManager
  lessons   — evolution lessons from EvolutionPipeline
  dialogues — dialogue history from DialogueManager

Storage: ~/.local/share/aaia/chroma/ (or persist_directory override for tests)
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import chromadb


_COLLECTIONS = ("actions", "traits", "lessons", "dialogues")
_DEFAULT_DIR = Path.home() / ".local" / "share" / "aaia" / "chroma"


class VectorMemory:
    """Semantic vector store wrapping ChromaDB."""

    def __init__(self, persist_directory: str = None):
        directory = persist_directory or str(_DEFAULT_DIR)
        Path(directory).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=directory)
        self._cols: Dict[str, Any] = {}
        for name in _COLLECTIONS:
            self._cols[name] = self._client.get_or_create_collection(name)

    # ------------------------------------------------------------------
    # Indexing
    # ------------------------------------------------------------------

    def index_action(self, action: str, reasoning: str,
                     outcome: str, timestamp: str) -> None:
        """Index a Scribe action_log entry."""
        document = f"{action} | {reasoning} | {outcome}"
        uid = f"action_{timestamp}_{hash(document) & 0xFFFFFFFF}"
        self._cols["actions"].upsert(
            documents=[document],
            metadatas=[{"action": action, "reasoning": reasoning,
                        "outcome": outcome, "timestamp": timestamp}],
            ids=[uid]
        )

    def index_trait(self, trait_name: str, trait_value: str,
                    confidence: float) -> None:
        """Index a master model trait."""
        document = f"{trait_name}: {trait_value}"
        uid = f"trait_{trait_name}_{hash(trait_value) & 0xFFFFFFFF}"
        self._cols["traits"].upsert(
            documents=[document],
            metadatas=[{"trait_name": trait_name, "trait_value": trait_value,
                        "confidence": confidence}],
            ids=[uid]
        )

    def index_lesson(self, lesson_text: str, cycle_id: str) -> None:
        """Index an evolution lesson."""
        uid = f"lesson_{cycle_id}_{hash(lesson_text) & 0xFFFFFFFF}"
        self._cols["lessons"].upsert(
            documents=[lesson_text],
            metadatas=[{"cycle_id": cycle_id}],
            ids=[uid]
        )

    def index_dialogue(self, command: str, understanding: str,
                       risks: str, alternatives: str) -> None:
        """Index a dialogue interaction."""
        document = f"{command} | {understanding} | {risks} | {alternatives}"
        uid = f"dialogue_{hash(document) & 0xFFFFFFFF}"
        self._cols["dialogues"].upsert(
            documents=[document],
            metadatas=[{"command": command, "understanding": understanding}],
            ids=[uid]
        )

    # ------------------------------------------------------------------
    # Querying
    # ------------------------------------------------------------------

    def query(self, text: str, collection: str,
              n_results: int = 5) -> List[Dict]:
        """
        Return up to n_results semantically related items from the collection.
        Returns [] for unknown collections or empty collections.
        """
        if collection not in self._cols:
            return []
        col = self._cols[collection]
        count = col.count()
        if count == 0:
            return []
        actual_n = min(n_results, count)
        results = col.query(query_texts=[text], n_results=actual_n)
        output = []
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            output.append({"document": doc, **meta})
        return output
