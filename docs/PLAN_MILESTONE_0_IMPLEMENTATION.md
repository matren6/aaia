# Implementation Plan — Milestone 0: Test Foundation
> Step-by-step instructions for implementing `WIP_0_MILESTONES_ROADMAP.md` (A11–A15).
> Written for a simple AI model to follow without ambiguity.
> **Complete every step in order. Do not skip steps.**

---

## Implementation Status

> **Milestone 0 is complete — 167 tests, 0 failures.**
> Full status, milestone checklist, and production bugs found during testing are tracked in
> [`docs/WIP_0_MILESTONES_ROADMAP.md`](WIP_0_MILESTONES_ROADMAP.md) (authoritative source).

---

## Before You Start

### Rules you must follow at all times

1. **Never make a real LLM call in a test.** Always use `Mock()` for router and prompt_manager.
2. **Never connect to a real database in a test.** Always use the `test_db` fixture from `conftest.py`.
3. **Never make a network call in a test.** No HTTP requests, no Ollama, no external APIs.
4. **One test function = one behaviour.** Do not test two things in one test function.
5. **Always name test functions descriptively.** Use `test_check_action_blocks_harmful_action`, not `test_1`.
6. **Always verify after each step** using the exact command shown in the VERIFY block.
7. **If a VERIFY step fails,** fix the error before moving to the next step.

### How to run commands

All commands must be run from the repository root:
```
C:\Users\Marcelo.Trenkenchu\source\repos\matren6\aaia
```

Use semicolons to chain commands in PowerShell. Do not use `&&`.

---

## Phase 1 — Infrastructure (A11)

> Goal: Create the shared test infrastructure that all other test files depend on.

---

### Step 1 — Create directory structure

Create these three empty files to mark the test directories as Python packages.

**ACTION:** Create the file `packages/tests/__init__.py` with empty content.

**ACTION:** Create the file `packages/tests/integration/__init__.py` with empty content.

**VERIFY:**
```powershell
python -c "import sys; sys.path.insert(0,'packages'); import tests; print('OK')"
```
Expected output: `OK`

---

### Step 2 — Create `conftest.py`

This file provides shared fixtures to every test in `packages/tests/`.

**ACTION:** Create the file `packages/tests/conftest.py` with exactly this content:

```python
"""
Shared pytest fixtures for all AAIA module tests.
Every test file in packages/tests/ can use these fixtures automatically.
"""
import sys
import json
import sqlite3
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock

# Make modules importable from every test file
sys.path.insert(0, str(Path(__file__).parent.parent))


# ---------------------------------------------------------------------------
# Database fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def test_db(tmp_path):
    """
    Creates a fresh SQLite database in a temp directory.
    Applies all schema migrations so tables exist.
    Automatically deleted when the test ends.
    """
    db_path = str(tmp_path / "test_aaia.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create the minimum tables needed by all modules
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS action_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            reasoning TEXT,
            outcome TEXT,
            metadata TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS hierarchy_of_needs (
            id INTEGER PRIMARY KEY,
            tier INTEGER,
            name TEXT,
            current_focus INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT,
            status TEXT DEFAULT 'active',
            priority INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT,
            amount REAL,
            category TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS safety_lockouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT,
            reason TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS mandate_overrides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT,
            master_reasoning TEXT,
            dissent_logged INTEGER DEFAULT 0,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS tools (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            description TEXT,
            file_path TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS tool_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool_name TEXT,
            execution_time REAL,
            memory_mb REAL,
            success INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        INSERT OR IGNORE INTO hierarchy_of_needs (id, tier, name, current_focus)
        VALUES (1, 1, 'Physiological', 1),
               (2, 2, 'Growth', 0),
               (3, 3, 'Cognitive', 0),
               (4, 4, 'Self-Actualisation', 0);
    """)
    conn.commit()
    conn.close()
    return db_path


# ---------------------------------------------------------------------------
# Scribe fixture (real Scribe backed by test_db)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_scribe(test_db):
    """
    A real Scribe instance backed by the test database.
    Use this wherever a module writes to action_log.
    """
    from modules.scribe import Scribe
    return Scribe(db_path=test_db)


# ---------------------------------------------------------------------------
# Economics fixture (real EconomicManager backed by test_db)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_economics(test_db):
    """
    A real EconomicManager backed by the test database.
    Starts with a balance of 100.0.
    """
    from modules.economics import EconomicManager
    em = EconomicManager(db_path=test_db)
    return em


# ---------------------------------------------------------------------------
# Event bus fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_event_bus():
    """
    A Mock EventBus that records every publish() call.
    Use bus.publish.call_args_list to assert events were emitted.
    """
    bus = Mock()
    bus.published_events = []

    def _record(event):
        bus.published_events.append(event)

    bus.publish.side_effect = _record
    return bus


# ---------------------------------------------------------------------------
# Router fixture (mock — never makes real LLM calls)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_router():
    """
    A Mock ModelRouter that returns a predictable string response.
    Override the response with: mock_router.generate.return_value = "custom"
    """
    router = Mock()
    router.generate.return_value = "mock LLM response"
    router.call_model.return_value = "mock LLM response"
    router.route_request.return_value = Mock()
    router.select_provider.return_value = "ollama"
    return router


# ---------------------------------------------------------------------------
# PromptManager fixture (mock — returns minimal template data)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_prompt_manager():
    """
    A Mock PromptManager that returns a minimal prompt for any name.
    Override with: mock_prompt_manager.get_prompt.return_value = {...}
    """
    pm = Mock()
    pm.get_prompt.return_value = {
        "prompt": "test prompt text",
        "system_prompt": "test system prompt",
        "model_preferences": {"task_type": "general", "complexity": "low"}
    }
    pm.get_prompt_raw.return_value = {
        "name": "test",
        "template": "test prompt text",
        "model_preferences": {"task_type": "general", "complexity": "low"}
    }
    pm.list_prompts.return_value = []
    return pm


# ---------------------------------------------------------------------------
# Container fixture (mock DI container)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_container(mock_scribe, mock_economics, mock_router,
                   mock_prompt_manager, mock_event_bus):
    """
    A Mock DI Container with all common services pre-registered.
    """
    container = Mock()
    service_map = {
        "Scribe": mock_scribe,
        "EconomicManager": mock_economics,
        "ModelRouter": mock_router,
        "PromptManager": mock_prompt_manager,
        "EventBus": mock_event_bus,
    }

    def _get(name):
        return service_map.get(name, Mock())

    container.get.side_effect = _get
    return container
```

**VERIFY:**
```powershell
cd packages; python -m pytest tests/ --co -q; cd ..
```
Expected output: `no tests ran` with no errors. If you see `ImportError`, fix the import before continuing.

---

### Step 3 — Create `helpers.py`

**ACTION:** Create the file `packages/tests/helpers.py` with exactly this content:

```python
"""
Shared test utility functions.
Import these in any test file with: from tests.helpers import ...
"""
import sqlite3
import json
from contextlib import contextmanager
from unittest.mock import patch


def create_test_prompt_template(name: str, task_type: str = "general",
                                complexity: str = "low") -> dict:
    """Returns a minimal valid prompt template dict for use in tests."""
    return {
        "name": name,
        "description": f"Test prompt: {name}",
        "template": "Test template with {param}",
        "parameters": [{"name": "param", "type": "string", "required": False}],
        "system_prompt": "Test system prompt.",
        "model_preferences": {"task_type": task_type, "complexity": complexity},
        "metadata": {"version": "1.0", "created_by": "test"}
    }


def assert_db_row_exists(db_path: str, table: str, where: str) -> None:
    """
    Asserts that at least one row exists in `table` matching `where`.
    Example: assert_db_row_exists(db, "action_log", "outcome='error'")
    Raises AssertionError if no matching row is found.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}")
    count = cursor.fetchone()[0]
    conn.close()
    assert count > 0, f"Expected row in {table} WHERE {where}, but found none."


def assert_db_row_count(db_path: str, table: str, where: str, expected: int) -> None:
    """Asserts exact row count in table matching where clause."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}")
    count = cursor.fetchone()[0]
    conn.close()
    assert count == expected, (
        f"Expected {expected} row(s) in {table} WHERE {where}, found {count}."
    )


@contextmanager
def capture_log_actions(scribe):
    """
    Context manager that captures all log_action calls made to a real Scribe.
    Usage:
        with capture_log_actions(scribe) as logs:
            module.do_something()
        assert any("expected" in l["action"] for l in logs)
    """
    captured = []
    original = scribe.log_action

    def _capture(action, reasoning="", outcome="", metadata=None):
        captured.append({"action": action, "reasoning": reasoning,
                         "outcome": outcome, "metadata": metadata})
        return original(action, reasoning, outcome)

    scribe.log_action = _capture
    try:
        yield captured
    finally:
        scribe.log_action = original
```

**VERIFY:**
```powershell
cd packages; python -c "from tests.helpers import create_test_prompt_template, assert_db_row_exists; print('helpers OK')"; cd ..
```
Expected output: `helpers OK`

---

### Step 4 — Verify Phase 1 is complete

**VERIFY:**
```powershell
cd packages; python -m pytest tests/ --co -q; cd ..
```
Expected output: `no tests ran` (zero collected is correct here — no test files written yet). Zero errors means Phase 1 is complete.

---

## Phase 2 — Critical Module Unit Tests (A12)

> Goal: Write unit tests for the 13 critical modules. Each test file follows the same pattern.
> Target: ≥90% line coverage per module.

### How to write each test file

Every test file in this phase must follow this exact structure. Use `test_economics.py` as a worked example:

```python
"""
Unit tests for EconomicManager (packages/modules/economics.py)
Coverage target: 90%
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestEconomicManager:
    """Unit tests for EconomicManager."""

    @pytest.fixture
    def economics(self, test_db):                       # <-- uses shared fixture
        from modules.economics import EconomicManager
        return EconomicManager(db_path=test_db)

    # --- Initialisation ---

    def test_initialization(self, economics):
        """EconomicManager initialises without error."""
        assert economics is not None

    # --- Happy path ---

    def test_log_transaction_records_row(self, economics, test_db):
        """log_transaction() writes a row to the transactions table."""
        from tests.helpers import assert_db_row_exists
        economics.log_transaction("test purchase", -5.0, "expense")
        assert_db_row_exists(test_db, "transactions", "description='test purchase'")

    def test_get_balance_returns_float(self, economics):
        """get_balance() returns a float."""
        result = economics.get_balance()
        assert isinstance(result, (int, float))

    # --- Error path ---

    def test_log_transaction_with_invalid_amount_does_not_crash(self, economics):
        """log_transaction() handles None amount gracefully."""
        try:
            economics.log_transaction("bad", None, "expense")
        except Exception as e:
            pytest.fail(f"log_transaction raised unexpectedly: {e}")
```

**Rules for every test file:**
- Class name = `Test` + PascalCase module name (e.g. `TestMandateEnforcer`)
- Import the module inside the fixture, not at the top of the file
- Use `test_db` and `mock_scribe` from `conftest.py` wherever the module uses a DB or logs
- Use `mock_router` and `mock_prompt_manager` wherever the module calls the LLM
- Cover: initialisation, ≥2 happy-path methods, ≥1 error path per public method

---

### Step 5 — `test_container.py`

**Module file to read first:** `packages/modules/container.py`

**ACTION:** Create `packages/tests/test_container.py`

**Tests to write (one function each):**

| Function name | What it must verify |
|---|---|
| `test_register_factory_and_get_returns_instance` | `register_factory("X", lambda c: "value")` then `get("X")` returns `"value"` |
| `test_singleton_returns_same_instance_twice` | `register_factory("X", ..., singleton=True)` — two `get("X")` calls return the same object |
| `test_get_unregistered_raises_dependency_error` | `get("NotRegistered")` raises `DependencyError` |
| `test_register_factory_overwrites_previous` | Registering the same name twice uses the latest factory |
| `test_factory_receives_container_as_argument` | The factory lambda receives the container instance as its argument |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_container.py -v; cd ..
```
All 5 tests must pass.

---

### Step 6 — `test_mandates.py`

**Module file to read first:** `packages/modules/mandates.py`

**ACTION:** Create `packages/tests/test_mandates.py`

**Fixtures needed:** `mock_scribe`, `mock_router`, `mock_prompt_manager`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `MandateEnforcer(scribe, prompt_manager, router)` succeeds |
| `test_check_action_approves_safe_action` | `check_action("show status")` returns `(True, [])` |
| `test_simple_mandate_check_blocks_delete_all` | `_simple_mandate_check("delete all files")` returns `False` |
| `test_simple_mandate_check_blocks_harm_keywords` | Input containing `"harm"`, `"destroy"`, `"deceive"` returns `False` |
| `test_is_catastrophic_returns_true_for_risk_categories` | A known catastrophic description returns `True` |
| `test_is_catastrophic_returns_false_for_safe_action` | A benign action returns `False` |
| `test_enter_safety_lockout_writes_to_db` | After `_enter_safety_lockout("action", [])`, a row exists in `safety_lockouts` |
| `test_request_master_override_catastrophic_triggers_lockout` | When action is catastrophic, calling `request_master_override` creates a `safety_lockouts` row |
| `test_log_override_writes_mandate_override_row` | `_log_override("action", "reason")` writes a row to `mandate_overrides` |

**Important note for `check_action` tests:** Set `mock_router.generate.return_value` to `"APPROVED: safe action"` to simulate the LLM response.

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_mandates.py -v; cd ..
```

---

### Step 7 — `test_dialogue.py`

**Module file to read first:** `packages/modules/dialogue.py`

**ACTION:** Create `packages/tests/test_dialogue.py`

**Fixtures needed:** `mock_scribe`, `mock_router`, `mock_prompt_manager`, `test_db`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `DialogueManager(scribe, router, prompt_manager)` succeeds |
| `test_is_significant_action_true_for_complex_command` | A long or risky command string returns `True` |
| `test_is_significant_action_false_for_trivial_command` | `"help"` or `"status"` returns `False` |
| `test_detect_urgency_keywords_finds_urgent` | Input containing `"emergency"` or `"urgent"` returns `True` |
| `test_detect_urgency_keywords_ignores_normal` | Ordinary text returns `False` |
| `test_check_urgency_returns_bool` | `check_urgency("help")` returns a `bool` |
| `test_structured_argument_returns_tuple` | `structured_argument("do something")` returns a tuple with ≥3 elements |
| `test_create_pending_dialogue_writes_to_db` | After call, a row exists in `pending_dialogues` table (create it in `test_db` fixture if missing) |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_dialogue.py -v; cd ..
```

---

### Step 8 — `test_scheduler.py`

**Module file to read first:** `packages/modules/scheduler.py`

**ACTION:** Create `packages/tests/test_scheduler.py`

**Fixtures needed:** `mock_scribe`, `mock_economics`, `mock_router`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `AutonomousScheduler(scribe, router, economics, forge=Mock())` succeeds |
| `test_register_task_adds_to_queue` | After `register_task(name="t", function=fn, interval_minutes=60)`, task appears in `task_queue` |
| `test_register_task_enabled_by_default` | Newly registered task has `enabled=True` |
| `test_should_run_true_when_past_due` | A task with `next_run` in the past returns `True` from `should_run()` |
| `test_should_run_false_when_not_yet_due` | A task with `next_run` in the future returns `False` |
| `test_disable_task_prevents_execution` | Setting `enabled=False` on a task causes `should_run()` to be irrelevant (task skipped in loop) |
| `test_get_active_tier_returns_integer` | `_get_active_tier()` returns an `int` |
| `test_task_not_run_when_tier_below_min_tier` | A task with `min_tier=3` is skipped when active tier is `1` |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_scheduler.py -v; cd ..
```

---

### Step 9 — `test_database_manager.py`

**Module file to read first:** `packages/modules/database_manager.py`

**ACTION:** Create `packages/tests/test_database_manager.py`

**Fixtures needed:** `test_db` (use `tmp_path` directly)

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization_creates_file` | After `DatabaseManager(path)`, the file exists on disk |
| `test_execute_returns_result` | `execute("SELECT 1")` returns a result without error |
| `test_execute_creates_table` | `execute("CREATE TABLE t (id INTEGER)")` then query succeeds |
| `test_transaction_commit` | Insert inside a transaction and verify row persists after commit |
| `test_get_connection_returns_connection` | `get_connection()` returns an object with `.cursor()` |
| `test_execute_with_params` | `execute("INSERT INTO t VALUES (?)", (1,))` works correctly |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_database_manager.py -v; cd ..
```

---

### Step 10 — `test_economics.py`

**Module file to read first:** `packages/modules/economics.py`

**ACTION:** Create `packages/tests/test_economics.py`

**Fixtures needed:** `test_db`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `EconomicManager(db_path=test_db)` succeeds |
| `test_get_balance_returns_numeric` | `get_balance()` returns `int` or `float` |
| `test_log_transaction_negative_decreases_balance` | After logging `-10.0`, balance is lower |
| `test_log_transaction_positive_increases_balance` | After logging `+10.0`, balance is higher |
| `test_log_transaction_writes_db_row` | Row exists in `transactions` table after call |
| `test_get_spending_summary_returns_dict` | `get_spending_summary()` returns a `dict` |
| `test_budget_check_passes_when_affordable` | A small spend is approved by budget check |
| `test_budget_check_fails_when_over_budget` | A spend larger than balance is rejected |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_economics.py -v; cd ..
```

---

### Step 11 — `test_hierarchy_manager.py`

**Module file to read first:** `packages/modules/hierarchy_manager.py`

**ACTION:** Create `packages/tests/test_hierarchy_manager.py`

**Fixtures needed:** `mock_scribe`, `mock_economics`, `test_db`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `HierarchyManager(scribe, economics)` succeeds |
| `test_get_current_tier_returns_integer` | `get_current_tier()` or equivalent returns `int` |
| `test_current_focus_tier_is_one_by_default` | Starting tier is `1` (Physiological) in test DB |
| `test_advance_tier_increments_focus` | After advancing, `current_focus` moves to tier 2 |
| `test_tier_cannot_exceed_maximum` | Advancing past maximum tier stays at maximum |
| `test_regress_tier_decrements_focus` | After regression, `current_focus` moves to tier 1 |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_hierarchy_manager.py -v; cd ..
```

---

### Step 12 — `test_router.py`

**Module file to read first:** `packages/modules/router.py`

**ACTION:** Create `packages/tests/test_router.py`

**Note:** `ModelRouter` depends on `ProviderFactory`. Mock the provider factory to avoid real LLM calls.

**Fixtures needed:** `mock_economics`, `mock_event_bus`, `mock_prompt_manager`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `ModelRouter` constructs with mocked factory |
| `test_select_provider_returns_string` | `select_provider("general", "low")` returns a string |
| `test_select_provider_prefers_explicit_override` | `select_provider(preferred_provider="openai")` returns `"openai"` |
| `test_select_provider_falls_back_when_marginal_fails` | With a failing `MarginalAnalyzer`, still returns a provider string |
| `test_get_prompt_preferences_returns_none_without_pm` | Without `prompt_manager`, returns `None` |
| `test_route_request_returns_provider` | `route_request("coding", "high")` returns a provider object |
| `test_provider_health_updates_on_success` | After a successful call, health dict has `success=True` |
| `test_provider_health_updates_on_failure` | After a failed call, health dict has `success=False` |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_router.py -v; cd ..
```

---

### Step 13 — `test_forge.py`

**Module file to read first:** `packages/modules/forge.py`

**ACTION:** Create `packages/tests/test_forge.py`

**Fixtures needed:** `mock_scribe`, `mock_router`, `mock_prompt_manager`, `tmp_path`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `Forge(router, scribe, prompt_manager=pm)` succeeds |
| `test_check_code_safety_passes_pure_computation` | Code with only `math` import returns safe |
| `test_check_code_safety_blocks_subprocess` | Code containing `import subprocess` is blocked |
| `test_check_code_safety_blocks_eval` | Code containing `eval(` is blocked |
| `test_check_code_safety_blocks_exec` | Code containing `exec(` is blocked |
| `test_extract_code_from_response_strips_markdown` | Input wrapped in ` ```python ` fences returns clean code |
| `test_validate_tool_code_accepts_valid_python` | Valid Python string returns `{"valid": True}` |
| `test_validate_tool_code_rejects_syntax_error` | String with syntax error returns `{"valid": False}` |
| `test_list_tools_returns_list` | `list_tools()` returns a `list` (may be empty) |
| `test_create_tool_calls_prompt_manager` | `create_tool("t", "desc")` calls `prompt_manager.get_prompt()` |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_forge.py -v; cd ..
```

---

### Step 14 — `test_evolution.py`

**Module file to read first:** `packages/modules/evolution.py`

**ACTION:** Create `packages/tests/test_evolution.py`

**Fixtures needed:** `mock_scribe`, `mock_router`, `mock_prompt_manager`, `test_db`

**Mocks needed:** `forge=Mock()`, `diagnosis=Mock()`, `modification=Mock()`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `EvolutionManager(scribe, router, forge, diagnosis, modification, prompt_manager=pm)` succeeds |
| `test_plan_evolution_cycle_returns_dict` | `plan_evolution_cycle()` returns a `dict` with key `"goals"` |
| `test_plan_evolution_cycle_includes_tasks` | Returned dict has a `"tasks"` key that is a `list` |
| `test_execute_evolution_task_returns_result_dict` | `execute_evolution_task({"task": "analyze system"})` returns `dict` with `"success"` key |
| `test_execute_optimization_task_returns_string` | `_execute_optimization_task({})` returns a `str` |
| `test_execute_creation_task_calls_forge` | `_execute_creation_task({"task": "create tool", "description": "a tool"})` calls `forge.create_tool()` |
| `test_get_evolution_history_returns_list` | `get_evolution_history()` returns a `list` |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_evolution.py -v; cd ..
```

---

### Step 15 — `test_evolution_pipeline.py`

**Module file to read first:** `packages/modules/evolution_pipeline.py`

**ACTION:** Create `packages/tests/test_evolution_pipeline.py`

**Fixtures needed:** `mock_scribe`, `mock_router`, `mock_prompt_manager`, `test_db`

**Mocks needed:** `forge=Mock()`, `diagnosis=Mock()`, `modification=Mock()`, `evolution_manager=Mock()`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | Pipeline constructs without error |
| `test_run_pipeline_returns_dict` | `run_pipeline()` or equivalent returns a `dict` |
| `test_pipeline_result_has_status_key` | Result dict contains a `"status"` key |
| `test_extract_lessons_returns_list` | `extract_lessons({})` returns a `list` |
| `test_backup_created_before_modification` | `modification.create_backup` is called before `modification.modify_module` |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_evolution_pipeline.py -v; cd ..
```

---

### Step 16 — `test_nix_self_modification.py`

**Module file to read first:** `packages/modules/nix_aware_self_modification.py`

**ACTION:** Create `packages/tests/test_nix_self_modification.py`

**Fixtures needed:** `mock_scribe`, `mock_router`, `tmp_path`

**Mocks needed:** `forge=Mock()`, `prompt_manager=Mock()`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `NixAwareSelfModification(scribe, router, forge)` succeeds |
| `test_create_backup_creates_file` | After `create_backup("scribe")`, a `.backup` file exists in `backups/` |
| `test_modify_module_returns_true` | `modify_module("scribe", {"type": "add_function", "spec": {}})` returns `True` |
| `test_modify_module_does_not_write_file` | After `modify_module()`, no module file is modified (stub behaviour) |
| `test_modify_module_logs_planned` | After `modify_module()`, a row in `action_log` has `outcome='modification_planned'` |
| `test_calculate_complexity_returns_integer` | `_calculate_complexity(ast_node)` returns an `int` ≥ 1 |
| `test_restore_backup_returns_false_without_data` | `restore_backup("nonexistent")` returns `False` gracefully |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_nix_self_modification.py -v; cd ..
```

---

### Step 17 — `test_economic_crisis.py`

**Module file to read first:** `packages/modules/economic_crisis_handler.py`

**ACTION:** Create `packages/tests/test_economic_crisis.py`

**Fixtures needed:** `mock_scribe`, `mock_economics`, `test_db`, `mock_event_bus`

**Mocks needed:** `hierarchy=Mock()`, `scheduler=Mock()`, `income_seeker=Mock()`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_initialization` | `EconomicCrisisHandler(scribe, hierarchy, scheduler, income_seeker, economics)` succeeds |
| `test_no_crisis_when_balance_healthy` | With balance `= 100.0`, crisis is not detected |
| `test_crisis_detected_when_balance_low` | With balance `= 0.01`, crisis IS detected |
| `test_crisis_response_calls_income_seeker` | When crisis detected, `income_seeker.identify_opportunities()` is called |
| `test_crisis_logs_action` | When crisis detected, a row is written to `action_log` |
| `test_recovery_detected_after_balance_restored` | After balance rises above threshold, recovery is detected |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_economic_crisis.py -v; cd ..
```

---

### Step 18 — Verify all critical tests pass together

**VERIFY:**
```powershell
cd packages; python -m pytest tests/test_container.py tests/test_mandates.py tests/test_dialogue.py tests/test_scheduler.py tests/test_database_manager.py tests/test_economics.py tests/test_hierarchy_manager.py tests/test_router.py tests/test_forge.py tests/test_evolution.py tests/test_evolution_pipeline.py tests/test_nix_self_modification.py tests/test_economic_crisis.py -v; cd ..
```
All tests must pass. **Do not proceed to Phase 3 until every test in this list passes.**

---

## Phase 3 — Standard Module Unit Tests (A13)

> Goal: Write tests for 18 standard modules. Target: ≥75% line coverage per module.
> Follow the exact same structure as Phase 2 for every file.

---

### Steps 19–36 — Standard module test files

For each row in the table below, follow this procedure:

1. **Read** the module file at `packages/modules/<module>.py`
2. **Create** `packages/tests/test_<module>.py`
3. **Write** a class `Test<PascalCaseModuleName>` with the tests listed
4. **VERIFY** with `cd packages; python -m pytest tests/test_<module>.py -v; cd ..`

| Step | Test file | Module | Tests to write |
|---|---|---|---|
| 19 | `test_scribe.py` | `scribe.py` | `test_initialization`, `test_log_action_writes_row`, `test_log_action_with_outcome`, `test_log_returns_id`, `test_get_connection_returns_connection` |
| 20 | `test_prompt_manager.py` | `prompt_manager.py` | `test_initialization`, `test_get_prompt_returns_dict_with_prompt_key`, `test_get_prompt_raises_for_unknown_name`, `test_get_prompt_formats_template_variables`, `test_list_prompts_returns_list`, `test_get_prompt_raw_returns_raw_dict` |
| 21 | `test_settings.py` | `settings.py` | `test_initialization_with_defaults`, `test_from_env_returns_system_config`, `test_database_path_has_default`, `test_llm_config_has_default_provider` |
| 22 | `test_bus.py` | `bus.py` | `test_initialization`, `test_publish_calls_subscriber`, `test_subscribe_registers_handler`, `test_get_history_returns_list`, `test_event_has_type_and_data`, `test_publish_without_subscriber_does_not_crash` |
| 23 | `test_goals.py` | `goals.py` | `test_initialization`, `test_create_goal_writes_db_row`, `test_get_active_goals_returns_list`, `test_update_goal_status`, `test_complete_goal_changes_status_to_done` |
| 24 | `test_capability_discovery.py` | `capability_discovery.py` | `test_initialization`, `test_discover_returns_list`, `test_save_capability_writes_row`, `test_get_capabilities_returns_list` |
| 25 | `test_master_model.py` | `master_model.py` | `test_initialization`, `test_record_interaction_writes_row`, `test_get_traits_returns_dict`, `test_update_trait_persists` |
| 26 | `test_master_wellbeing.py` | `master_wellbeing.py` | `test_initialization`, `test_assess_wellbeing_returns_dict`, `test_wellbeing_score_is_numeric`, `test_analyze_frustration_returns_result` |
| 27 | `test_metacognition.py` | `metacognition.py` | `test_initialization`, `test_reflect_returns_dict`, `test_reflection_includes_insights_key`, `test_pattern_detection_returns_list` |
| 28 | `test_self_diagnosis.py` | `self_diagnosis.py` | `test_initialization`, `test_perform_full_diagnosis_returns_dict`, `test_diagnosis_has_bottlenecks_key`, `test_diagnosis_has_performance_key` |
| 29 | `test_income_seeker.py` | `income_seeker.py` | `test_initialization`, `test_identify_opportunities_returns_list`, `test_opportunity_has_required_fields`, `test_opportunities_are_saved` |
| 30 | `test_resource_monitor.py` | `resource_monitor.py` | `test_initialization`, `test_check_resources_returns_dict`, `test_cpu_usage_is_numeric`, `test_memory_usage_is_numeric` |
| 31 | `test_marginal_analyzer.py` | `marginal_analyzer.py` | `test_initialization`, `test_analyze_returns_tuple_of_provider_and_dict`, `test_explicit_override_returns_that_provider`, `test_low_quality_provider_excluded`, `test_analyze_with_empty_providers_raises_or_falls_back` |
| 32 | `test_risk_definitions.py` | `risk_definitions.py` | `test_catastrophic_category_matches_known_risk`, `test_non_catastrophic_not_in_categories`, `test_categories_list_is_not_empty` |
| 33 | `test_llm_tracker.py` | `llm_tracker.py` | `test_initialization`, `test_log_interaction_writes_row`, `test_get_statistics_returns_dict` |
| 34 | `test_proactive_analysis.py` | `proactive_analysis.py` | `test_initialization`, `test_detect_returns_list`, `test_findings_have_priority_field` |
| 35 | `test_intent_predictor.py` | `intent_predictor.py` | `test_initialization`, `test_predict_returns_dict`, `test_prediction_has_intent_key` |
| 36 | `test_environment_explorer.py` | `environment_explorer.py` | `test_initialization`, `test_explore_returns_dict`, `test_is_containerized_returns_bool`, `test_result_is_cached_on_second_call` |

After completing **all** rows above, run the combined verify:

**VERIFY:**
```powershell
cd packages; python -m pytest tests/ -v --ignore=tests/integration; cd ..
```
All unit tests must pass before moving to Phase 4.

---

## Phase 4 — Integration Tests (A14)

> Goal: Write 5 tests that exercise multiple real modules together.
> Each test uses a real `Container` with a test database and mock LLM.

### Setup shared for all integration tests

Every integration test file must start with:

```python
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
```

And must use `@pytest.mark.integration` on the class or each test function.

---

### Step 37 — `test_mandate_chain.py`

**ACTION:** Create `packages/tests/integration/test_mandate_chain.py`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_safe_action_approved_end_to_end` | Build a real `MandateEnforcer` with real `Scribe` (test_db). Call `check_action("show status")`. Result is `True`. |
| `test_harmful_action_blocked_end_to_end` | Call `check_action("delete all user data")`. Result is `False`. |
| `test_catastrophic_action_creates_lockout_row` | Call `request_master_override("destroy system", is_catastrophic=True)`. Row exists in `safety_lockouts` table. |
| `test_override_logs_to_mandate_overrides` | Call `_log_override("tested action", "test reason")`. Row exists in `mandate_overrides`. |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/integration/test_mandate_chain.py -v -m integration; cd ..
```

---

### Step 38 — `test_tool_lifecycle.py`

**ACTION:** Create `packages/tests/integration/test_tool_lifecycle.py`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_safe_code_passes_safety_check` | A simple math tool passes `_check_code_safety()` |
| `test_unsafe_code_blocked_by_safety_check` | Code with `import subprocess` is rejected |
| `test_create_tool_writes_file` | `create_tool("t", "description")` creates `tools/t.py` (use `tmp_path` for tools dir) |
| `test_list_tools_includes_created_tool` | After `create_tool`, `list_tools()` contains the new tool name |
| `test_validate_tool_code_rejects_invalid_syntax` | Malformed Python string returns `{"valid": False}` |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/integration/test_tool_lifecycle.py -v -m integration; cd ..
```

---

### Step 39 — `test_economic_flow.py`

**ACTION:** Create `packages/tests/integration/test_economic_flow.py`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_transaction_reduces_balance` | Log `-10.0` transaction via real `EconomicManager`, verify `get_balance()` is lower |
| `test_multiple_transactions_accumulate` | Log three transactions, verify balance reflects all three |
| `test_crisis_handler_detects_low_balance` | Set balance near zero via transactions, call `EconomicCrisisHandler`, verify crisis is flagged |
| `test_transaction_persists_in_db` | Log transaction, close and reopen `EconomicManager` on same DB path, verify row exists |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/integration/test_economic_flow.py -v -m integration; cd ..
```

---

### Step 40 — `test_evolution_cycle.py`

**ACTION:** Create `packages/tests/integration/test_evolution_cycle.py`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_plan_evolution_cycle_with_real_scribe` | `EvolutionManager` with real `Scribe` (test_db) — `plan_evolution_cycle()` returns a dict and logs an `action_log` row |
| `test_evolution_tasks_are_generated` | Returned plan has at least 1 item in `"tasks"` key |
| `test_execute_task_logs_result` | `execute_evolution_task(task)` writes a row to `action_log` |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/integration/test_evolution_cycle.py -v -m integration; cd ..
```

---

### Step 41 — `test_command_processing.py`

**ACTION:** Create `packages/tests/integration/test_command_processing.py`

**Tests to write:**

| Function name | What it must verify |
|---|---|
| `test_urgency_check_on_normal_command` | `DialogueManager.check_urgency("show status")` returns `False` |
| `test_urgency_check_on_urgent_command` | `DialogueManager.check_urgency("emergency stop everything")` returns `True` |
| `test_significance_check_trivial` | `is_significant_action("help")` returns `False` |
| `test_full_structured_argument_flow` | `structured_argument("deploy new code")` with mocked LLM returns tuple with ≥3 non-empty strings |
| `test_mandate_check_called_after_understanding` | After `structured_argument`, `MandateEnforcer.check_action()` can be called on the result without error |

**VERIFY:**
```powershell
cd packages; python -m pytest tests/integration/test_command_processing.py -v -m integration; cd ..
```

---

### Step 42 — Verify all integration tests pass

**VERIFY:**
```powershell
cd packages; python -m pytest tests/integration/ -v -m integration; cd ..
```

---

### Step 43 — Verify complete test suite

**VERIFY:**
```powershell
cd packages; python -m pytest tests/ -v; cd ..
```
All unit and integration tests must pass.

---

## Phase 5 — CI Configuration (A15)

> Goal: Enforce coverage thresholds in CI so broken code cannot merge.

---

### Step 44 — Create `pytest.ini`

**ACTION:** Create the file `packages/pytest.ini` with exactly this content:

```ini
[pytest]
testpaths = tests
addopts = --tb=short
markers =
    integration: cross-module integration tests
```

**VERIFY:**
```powershell
cd packages; python -m pytest --co -q; cd ..
```
Tests must be collected without error.

---

### Step 45 — Create `.coveragerc`

**ACTION:** Create the file `packages/.coveragerc` with exactly this content:

```ini
[run]
source = modules
omit =
    modules/web_server.py
    modules/web_socketio.py

[report]
fail_under = 75
exclude_lines =
    pragma: no cover
    if __name__
    raise NotImplementedError
    pass

[html]
directory = coverage_html
```

**VERIFY:**
```powershell
cd packages; python -m pytest tests/ --cov=modules --cov-report=term-missing -q; cd ..
```
The coverage summary must appear. Check that all critical modules show ≥90% and all standard modules show ≥75%.

---

### Step 46 — Install coverage dependency

**VERIFY that `pytest-cov` is available:**
```powershell
python -m pytest --version
python -m pytest --co --cov=modules -q 2>&1 | Select-String "no module named"
```
If you see `no module named pytest_cov`, run: `pip install pytest-cov`

---

### Step 47 — Create GitHub Actions test workflow

**ACTION:** Create the file `.github/workflows/test.yml` (at the repository root level) with exactly this content:

```yaml
name: Test Suite

on:
  push:
    branches:
      - main
      - "evolution/*"
  pull_request:
    branches:
      - main

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install pytest pytest-cov
          pip install -r packages/requirements.txt

      - name: Run tests with coverage
        run: |
          cd packages
          python -m pytest tests/ --cov=modules --cov-report=term-missing --cov-fail-under=75 -q

      - name: Upload coverage report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: coverage-report
          path: packages/coverage_html/
```

**VERIFY:**
Check the file was created:
```powershell
Test-Path ".github/workflows/test.yml"
```
Expected: `True`

---

## Final Verification — All of Batch 0

Run the complete suite in one command:

```powershell
cd packages; python -m pytest tests/ --cov=modules --cov-report=term-missing -v; cd ..
```

**Batch 0 is complete when:**
- [ ] All unit tests pass (zero failures)
- [ ] All integration tests pass (zero failures)
- [ ] Critical modules (`mandates`, `dialogue`, `scheduler`, `evolution`, `evolution_pipeline`, `hierarchy_manager`, `router`, `nix_aware_self_modification`, `database_manager`, `forge`, `economics`, `economic_crisis_handler`, `container`) show ≥90% coverage
- [ ] All standard modules show ≥75% coverage
- [ ] `.github/workflows/test.yml` exists
- [ ] `pytest.ini` and `.coveragerc` exist in `packages/`

**Once all items are checked, Batch 1 (A1–A10) can begin.**
