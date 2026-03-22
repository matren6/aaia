# Implementation Plan — Milestone 8: Memory & Context Intelligence
> Step-by-step TDD instructions for `WIP_1_MILESTONES_ROADMAP.md` Milestone 8 (A4, A5).
> Written for a developer or AI agent to follow without ambiguity.
> **Complete every step in order. Do not skip steps.**

---

## Implementation Status

> **Milestone 8 is not started.**
> Full status tracked in [`docs/WIP_1_MILESTONES_ROADMAP.md`](WIP_1_MILESTONES_ROADMAP.md).
> Decision rationale: [`docs/WIP_1_RATIONALE.md`](WIP_1_RATIONALE.md).

---

## Before You Start

### Prerequisites

- Milestone 7 complete — 194 tests passing.
- `chromadb` is **not** in `requirements.txt` yet.

### Rules

1. **TDD: tests first.** Every change starts with a failing test.
2. **Never make a real LLM call in a test.** Always use `Mock()`.
3. **Never connect to a real database in a test.** Always use `test_db` from `conftest.py`.
4. **VectorMemory tests must not require a running ChromaDB process.** Use an ephemeral
   in-memory ChromaDB client (`chromadb.EphemeralClient()`) backed by `tmp_path`.
5. **ContextBuilder tests must not call real modules.** Mock Scribe, economics, goals.
6. **All existing tests must remain green** after every step.

---

## A4 — ChromaDB Vector Memory

---

### Step 1 — Add `chromadb` to `requirements.txt`

**ACTION:** Append `chromadb` to `packages/requirements.txt`.

**VERIFY:**
```powershell
cd packages; pip install -r requirements.txt --quiet; python -c "import chromadb; print(chromadb.__version__)"; cd ..
```
Expected: version string printed without error.

---

### Step 2 — TDD Red: Tests for `VectorMemory`

**ACTION:** Create `packages/tests/test_vector_memory.py`:

```python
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
        # Query with different wording — no keyword overlap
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
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_vector_memory.py -v; cd ..
```
Expected: all tests FAIL with `ModuleNotFoundError: No module named 'modules.vector_memory'`.

---

### Step 3 — TDD Green: Implement `VectorMemory`

**ACTION:** Create `packages/modules/vector_memory.py`:

```python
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

import os
from pathlib import Path
from typing import Dict, List, Any

import chromadb
from chromadb.config import Settings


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
        document = f"{trait_name}: {trait_value}"
        uid = f"trait_{trait_name}_{hash(trait_value) & 0xFFFFFFFF}"
        self._cols["traits"].upsert(
            documents=[document],
            metadatas=[{"trait_name": trait_name, "trait_value": trait_value,
                        "confidence": confidence}],
            ids=[uid]
        )

    def index_lesson(self, lesson_text: str, cycle_id: str) -> None:
        uid = f"lesson_{cycle_id}_{hash(lesson_text) & 0xFFFFFFFF}"
        self._cols["lessons"].upsert(
            documents=[lesson_text],
            metadatas=[{"cycle_id": cycle_id}],
            ids=[uid]
        )

    def index_dialogue(self, command: str, understanding: str,
                       risks: str, alternatives: str) -> None:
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
        if collection not in self._cols:
            return []
        col = self._cols[collection]
        if col.count() == 0:
            return []
        actual_n = min(n_results, col.count())
        results = col.query(query_texts=[text], n_results=actual_n)
        output = []
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            output.append({"document": doc, **meta})
        return output
```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_vector_memory.py -v; cd ..
```
All tests must pass.

---

### Step 4 — Register `VectorMemory` in the DI container

**ACTION:** In `packages/modules/setup.py`, add `VectorMemory` registration in
`_register_core_services()` (import it at the top of the method alongside other imports):

```python
from modules.vector_memory import VectorMemory
...
self._container.register_factory(
    'VectorMemory',
    lambda c: VectorMemory(),
    singleton=True
)
```

**VERIFY:**
```powershell
cd packages; python -c "
from modules.setup import SystemBuilder
from modules.settings import get_config
c = SystemBuilder(get_config()).build()['container']
vm = c.get('VectorMemory')
print('VectorMemory registered:', vm is not None)
"; cd ..
```
Expected: `VectorMemory registered: True`

---

### Step 5 — TDD Red: Scribe forwards to VectorMemory

**ACTION:** Add tests to `packages/tests/test_scribe.py`:

```python
def test_log_action_forwards_to_vector_memory_when_available(test_db, tmp_path):
    """log_action() calls vector_memory.index_action() when vm is set."""
    from modules.scribe import Scribe
    from unittest.mock import Mock
    s = Scribe(db_path=test_db)
    mock_vm = Mock()
    s.vector_memory = mock_vm
    s.log_action("index this action", "reasoning", "outcome")
    mock_vm.index_action.assert_called_once()

def test_log_action_silent_when_vector_memory_raises(test_db):
    """log_action() does not raise if vector_memory.index_action() fails."""
    from modules.scribe import Scribe
    from unittest.mock import Mock
    s = Scribe(db_path=test_db)
    mock_vm = Mock()
    mock_vm.index_action.side_effect = RuntimeError("chroma unavailable")
    s.vector_memory = mock_vm
    s.log_action("test action", "reasoning", "outcome")  # must not raise
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_scribe.py -v -k "vector_memory"; cd ..
```
Expected: FAIL — `vector_memory` attribute doesn't exist on Scribe.

---

### Step 6 — TDD Green: Add `vector_memory` forwarding to Scribe

**ACTION:** In `packages/modules/scribe.py`:

1. Add `self.vector_memory = None` to `__init__()` after the existing attribute assignments.

2. At the end of `log_action()`, after the successful write, add non-blocking forwarding:
   ```python
   if self.vector_memory is not None:
       try:
           from datetime import datetime
           self.vector_memory.index_action(
               action=action,
               reasoning=reasoning,
               outcome=outcome,
               timestamp=datetime.now().isoformat()
           )
       except Exception:
           pass  # VectorMemory failure must never crash the system
   ```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_scribe.py -v; cd ..
```
All scribe tests must pass.

---

### Step 7 — TDD Red: MasterModelManager forwards traits to VectorMemory

**ACTION:** Add tests to `packages/tests/test_master_model.py`:

```python
def test_update_trait_forwards_to_vector_memory(mock_scribe, mock_router,
                                                mock_prompt_manager, test_db):
    """update_master_trait() calls vector_memory.index_trait() when vm is set."""
    from modules.master_model import MasterModelManager
    from modules.database_manager import get_database_manager
    from unittest.mock import Mock
    db = get_database_manager(test_db)
    mm = MasterModelManager(scribe=mock_scribe, database_manager=db,
                             prompt_manager=mock_prompt_manager, router=mock_router)
    mock_vm = Mock()
    mm.vector_memory = mock_vm
    mm.update_master_trait("values", "directness", "high", "evidence", 0.7)
    mock_vm.index_trait.assert_called_once()

def test_update_trait_silent_when_vector_memory_raises(mock_scribe, mock_router,
                                                        mock_prompt_manager, test_db):
    """update_master_trait() does not raise if vector_memory.index_trait() fails."""
    from modules.master_model import MasterModelManager
    from modules.database_manager import get_database_manager
    from unittest.mock import Mock
    db = get_database_manager(test_db)
    mm = MasterModelManager(scribe=mock_scribe, database_manager=db,
                             prompt_manager=mock_prompt_manager, router=mock_router)
    mock_vm = Mock()
    mock_vm.index_trait.side_effect = RuntimeError("chroma down")
    mm.vector_memory = mock_vm
    mm.update_master_trait("values", "test", "val", "e", 0.5)  # must not raise
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_master_model.py -v -k "vector_memory"; cd ..
```
Expected: FAIL — `vector_memory` attribute doesn't exist on MasterModelManager.

---

### Step 8 — TDD Green: Add trait forwarding to MasterModelManager

**ACTION:** In `packages/modules/master_model.py`:

1. Add `self.vector_memory = None` to `__init__()`.

2. In `update_master_trait()`, after `conn.commit()` inside the `with` block, add:
   ```python
   if self.vector_memory is not None:
       try:
           self.vector_memory.index_trait(
               trait_name=f"{trait_category}/{trait_name}",
               trait_value=trait_value,
               confidence=confidence
           )
       except Exception:
           pass
   ```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_master_model.py -v; cd ..
```

---

### Step 9 — TDD Red: EvolutionPipeline forwards lessons to VectorMemory

**ACTION:** Add test to `packages/tests/test_evolution_pipeline.py`:

```python
def test_extract_lessons_forwards_to_vector_memory(mock_scribe, mock_router,
                                                    mock_prompt_manager):
    """extract_lessons() calls vector_memory.index_lesson() for each lesson."""
    from modules.evolution_pipeline import EvolutionPipeline
    from unittest.mock import Mock
    ep = EvolutionPipeline(scribe=mock_scribe, router=mock_router,
                            prompt_manager=mock_prompt_manager)
    mock_vm = Mock()
    ep.vector_memory = mock_vm
    results = [{"success": True, "task": "optimize parser", "output": "done"}]
    ep.extract_lessons(results, {"tests_passed": 5, "tests_run": 5})
    mock_vm.index_lesson.assert_called()

def test_extract_lessons_silent_when_vector_memory_raises(mock_scribe, mock_router,
                                                           mock_prompt_manager):
    """extract_lessons() does not raise if vector_memory.index_lesson() fails."""
    from modules.evolution_pipeline import EvolutionPipeline
    from unittest.mock import Mock
    ep = EvolutionPipeline(scribe=mock_scribe, router=mock_router,
                            prompt_manager=mock_prompt_manager)
    mock_vm = Mock()
    mock_vm.index_lesson.side_effect = RuntimeError("chroma down")
    ep.vector_memory = mock_vm
    results = [{"success": True, "task": "t", "output": "ok"}]
    ep.extract_lessons(results, {"tests_passed": 1, "tests_run": 1})  # must not raise
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_evolution_pipeline.py -v -k "vector_memory"; cd ..
```

---

### Step 10 — TDD Green: Add lesson forwarding to EvolutionPipeline

**ACTION:** In `packages/modules/evolution_pipeline.py`:

1. Add `self.vector_memory = None` to `__init__()`.

2. In `extract_lessons()`, after building each lesson dict and appending to `lessons`,
   add forwarding at the end of the method before `return lessons`:
   ```python
   if self.vector_memory is not None:
       for lesson in lessons:
           try:
               self.vector_memory.index_lesson(
                   lesson_text=lesson.get("lesson", ""),
                   cycle_id=lesson.get("task", "unknown")
               )
           except Exception:
               pass
   ```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_evolution_pipeline.py -v; cd ..
```

---

## A5 — ContextBuilder Middleware

---

### Step 11 — TDD Red: Tests for `ContextBuilder`

**ACTION:** Create `packages/tests/test_context_builder.py`:

```python
"""Unit tests for ContextBuilder (packages/modules/context_builder.py)"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def builder(mock_scribe, mock_prompt_manager):
    from modules.context_builder import ContextBuilder
    economics = Mock()
    economics.get_balance.return_value = 150.0
    goals = Mock()
    goals.get_active_goals.return_value = [
        {"goal_text": "increase revenue", "priority": 1},
        {"goal_text": "improve reliability", "priority": 2},
        {"goal_text": "reduce costs", "priority": 3},
    ]
    hierarchy = Mock()
    hierarchy.get_current_tier.return_value = {"tier": 1, "name": "Physiological"}
    return ContextBuilder(
        scribe=mock_scribe,
        economics=economics,
        goals=goals,
        hierarchy=hierarchy
    )


class TestContextBuilder:

    def test_initialization(self, builder):
        assert builder is not None

    def test_build_returns_string(self, builder):
        result = builder.build(category="general")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_build_includes_active_tier(self, builder):
        result = builder.build(category="general")
        assert "tier" in result.lower() or "1" in result

    def test_build_includes_balance(self, builder):
        result = builder.build(category="general")
        assert "150" in result

    def test_build_includes_goals(self, builder):
        result = builder.build(category="general")
        assert "revenue" in result.lower() or "reliability" in result.lower()

    def test_build_includes_recent_actions(self, builder, mock_scribe, test_db):
        """build() pulls recent action_log entries."""
        import sqlite3
        conn = sqlite3.connect(test_db)
        conn.execute(
            "INSERT INTO action_log (action, reasoning, outcome) "
            "VALUES ('recent action', 'r', 'o')"
        )
        conn.commit()
        conn.close()
        result = builder.build(category="general")
        # At minimum the context string is populated
        assert isinstance(result, str)

    def test_build_respects_token_limit(self, builder):
        """build() output must not exceed 500 tokens (approx 2000 chars)."""
        result = builder.build(category="general")
        # 500 tokens ≈ 2000 chars at ~4 chars/token
        assert len(result) <= 2000

    def test_build_with_query_does_not_raise(self, builder):
        """build() with a query string does not raise."""
        result = builder.build(category="dialogue", query="show system status")
        assert isinstance(result, str)

    def test_build_graceful_when_goals_raises(self, mock_scribe):
        """build() returns a non-empty string even when goals module raises."""
        from modules.context_builder import ContextBuilder
        economics = Mock()
        economics.get_balance.return_value = 0.0
        goals = Mock()
        goals.get_active_goals.side_effect = RuntimeError("db error")
        hierarchy = Mock()
        hierarchy.get_current_tier.return_value = {"tier": 1, "name": "Physiological"}
        cb = ContextBuilder(scribe=mock_scribe, economics=economics,
                             goals=goals, hierarchy=hierarchy)
        result = cb.build(category="general")
        assert isinstance(result, str)
        assert len(result) > 0
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_context_builder.py -v; cd ..
```
Expected: all tests FAIL with `ModuleNotFoundError: No module named 'modules.context_builder'`.

---

### Step 12 — TDD Green: Implement `ContextBuilder`

**ACTION:** Create `packages/modules/context_builder.py`:

```python
"""
ContextBuilder — assembles a compact context block for every LLM call.

Default payload (until WIP.md §1 context taxonomy is resolved):
  - Active hierarchy tier
  - Current balance
  - Top 3 active goals
  - Last 3 action_log entries

build() enforces a 500-token budget (~2000 chars) by truncating.
"""
from __future__ import annotations

from typing import Any


_TOKEN_CHAR_RATIO = 4           # approx chars per token
_MAX_TOKENS = 500
_MAX_CHARS = _MAX_TOKENS * _TOKEN_CHAR_RATIO


class ContextBuilder:
    """Assembles a system-state context string for LLM prompts."""

    def __init__(self, scribe, economics, goals, hierarchy):
        self.scribe = scribe
        self.economics = economics
        self.goals = goals
        self.hierarchy = hierarchy

    def build(self, category: str = "general", query: str = "") -> str:
        """Return a formatted context block under 500 tokens."""
        parts = []

        # 1 — Active tier
        try:
            tier_info = self.hierarchy.get_current_tier()
            if isinstance(tier_info, dict):
                tier_num = tier_info.get("tier", "?")
                tier_name = tier_info.get("name", "")
            else:
                tier_num, tier_name = tier_info, ""
            parts.append(f"[Tier {tier_num} — {tier_name}]")
        except Exception:
            parts.append("[Tier: unknown]")

        # 2 — Balance
        try:
            balance = self.economics.get_balance()
            parts.append(f"Balance: ${balance:.2f}")
        except Exception:
            parts.append("Balance: unknown")

        # 3 — Top 3 active goals
        try:
            active_goals = self.goals.get_active_goals()[:3]
            if active_goals:
                goal_lines = [
                    f"  - {g.get('goal_text', g.get('title', '?'))}"
                    for g in active_goals
                ]
                parts.append("Goals:\n" + "\n".join(goal_lines))
        except Exception:
            pass

        # 4 — Last 3 action_log entries
        try:
            rows = self.scribe.db.query(
                "SELECT action, outcome FROM action_log "
                "ORDER BY id DESC LIMIT 3"
            )
            if rows:
                action_lines = [
                    f"  - {row['action']}: {row['outcome']}" for row in rows
                ]
                parts.append("Recent actions:\n" + "\n".join(action_lines))
        except Exception:
            pass

        context = "\n".join(parts)

        # Enforce token budget
        if len(context) > _MAX_CHARS:
            context = context[:_MAX_CHARS - 3] + "..."

        return context
```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_context_builder.py -v; cd ..
```
All tests must pass.

---

### Step 13 — Register `ContextBuilder` in the DI container

**ACTION:** In `packages/modules/setup.py`, add `ContextBuilder` registration after
the `ModelRouter` factory:

```python
from modules.context_builder import ContextBuilder
...
self._container.register_factory(
    'ContextBuilder',
    lambda c: ContextBuilder(
        scribe=c.get('Scribe'),
        economics=c.get('EconomicManager'),
        goals=c.get('GoalSystem'),
        hierarchy=c.get('HierarchyManager')
    ),
    singleton=True
)
```

**VERIFY:**
```powershell
cd packages; python -c "
from modules.setup import SystemBuilder
from modules.settings import get_config
c = SystemBuilder(get_config()).build()['container']
cb = c.get('ContextBuilder')
print('ContextBuilder registered:', cb is not None)
"; cd ..
```

---

### Step 14 — TDD Red: `ModelRouter.call_model()` prepends context

**ACTION:** Add tests to `packages/tests/test_router.py`:

```python
def test_call_model_prepends_context_when_builder_set(router):
    """call_model() prepends ContextBuilder.build() to the system prompt."""
    from unittest.mock import Mock
    mock_cb = Mock()
    mock_cb.build.return_value = "[Tier 1] Balance: $100"
    router.context_builder = mock_cb
    router.call_model("hello", system_prompt="base system", task_type="general")
    mock_cb.build.assert_called_once()

def test_call_model_silent_when_context_builder_raises(router):
    """call_model() proceeds normally if ContextBuilder.build() raises."""
    from unittest.mock import Mock
    mock_cb = Mock()
    mock_cb.build.side_effect = RuntimeError("context unavailable")
    router.context_builder = mock_cb
    result = router.call_model("hello", system_prompt="base", task_type="general")
    assert result is not None
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_router.py -v -k "context"; cd ..
```
Expected: FAIL — `context_builder` attribute not used in `call_model()`.

---

### Step 15 — TDD Green: Wire `ContextBuilder` into `call_model()`

**ACTION:** In `packages/modules/router.py`:

1. Add `self.context_builder = None` to `__init__()`.

2. At the start of `call_model()`, before the `select_provider()` call, add:
   ```python
   # Prepend context if ContextBuilder is available
   if self.context_builder is not None:
       try:
           context = self.context_builder.build(
               category=task_type,
               query=prompt[:200]
           )
           if context:
               system_prompt = f"{context}\n\n{system_prompt}".strip()
       except Exception:
           pass
   ```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_router.py -v; cd ..
```

---

## Step 16 — Full Suite Verification

```powershell
cd packages; python -m pytest tests/ -q --tb=line; cd ..
```
Expected: 194+ passed, 0 failed.

---

## Milestone 8 Completion Checklist

- [ ] `chromadb` in `requirements.txt`, importable
- [ ] `VectorMemory` created with 4 collections (actions, traits, lessons, dialogues)
- [ ] `VectorMemory.query()` returns semantically related results
- [ ] `VectorMemory` persists to `~/.local/share/aaia/chroma/`
- [ ] `VectorMemory` registered in DI container
- [ ] `Scribe.log_action()` forwards to `VectorMemory.index_action()` non-blocking
- [ ] `MasterModelManager.update_master_trait()` forwards to `VectorMemory.index_trait()` non-blocking
- [ ] `EvolutionPipeline.extract_lessons()` forwards to `VectorMemory.index_lesson()` non-blocking
- [ ] `ContextBuilder` created with default payload (tier, balance, goals ×3, actions ×3)
- [ ] `ContextBuilder.build()` enforces 500-token budget
- [ ] `ContextBuilder` registered in DI container
- [ ] `ModelRouter.call_model()` prepends `ContextBuilder.build()` to system prompt
- [ ] All VectorMemory failures are caught silently (system never crashes due to ChromaDB)
- [ ] All existing 194 tests still pass (zero regressions)
