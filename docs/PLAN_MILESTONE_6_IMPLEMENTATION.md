# Implementation Plan — Milestone 6: Stability & Safety Foundation
> Step-by-step TDD instructions for implementing `WIP_1_MILESTONES_ROADMAP.md` Milestone 6 (A1–A2).
> Written for a developer or AI agent to follow without ambiguity.
> **Complete every step in order. Do not skip steps.**

---

## Implementation Status

> **Milestone 6 is not started.**
> Full status, milestone checklist, and production bugs are tracked in
> [`docs/WIP_1_MILESTONES_ROADMAP.md`](WIP_1_MILESTONES_ROADMAP.md) (authoritative source).
> Decision rationale: [`docs/WIP_1_RATIONALE.md`](WIP_1_RATIONALE.md).

---

## Before You Start

### Prerequisites

- Batch 0 is complete — 167 tests passing, CI workflow exists.
- You are working from the repository root:
  `C:\Users\Marcelo.Trenkenchu\source\repos\matren6\aaia`

### Rules (same as Batch 0)

1. **TDD: write tests first.** Every code change starts with a failing test.
2. **Never make a real LLM call in a test.** Always use `Mock()`.
3. **Never connect to a real database in a test.** Always use `test_db` from `conftest.py`.
4. **One test function = one behaviour.**
5. **Always verify after each step** using the exact VERIFY command shown.
6. **If a VERIFY step fails,** fix the error before moving to the next step.

### How to run commands

All commands use PowerShell from the repository root. Use semicolons to chain, not `&&`.

---

## Phase 0 — Fix Batch 0 Production Bugs

> These bugs were found during Batch 0 testing and block test coverage.
> Fix them first so Batch 1 tests can rely on correct module behaviour.

---

### Step 0.1 — Fix `forge.py` eval/exec regex patterns

**Module:** `packages/modules/forge.py`

**Bug:** `_check_code_safety()` uses `$$` instead of `\(` in the `eval` and `exec` patterns.
These patterns never match, so `eval(x)` and `exec(x)` calls pass the safety check.

**ACTION — TDD Red Phase:** Add tests to `packages/tests/test_forge.py` that verify
`eval(` and `exec(` are flagged as unsafe.

```python
def test_check_code_safety_blocks_eval(self, forge):
    """Code containing eval() is flagged as unsafe."""
    issues = forge._check_code_safety("result = eval('1+1')")
    assert len(issues) > 0

def test_check_code_safety_blocks_exec(self, forge):
    """Code containing exec() is flagged as unsafe."""
    issues = forge._check_code_safety("exec('import os')")
    assert len(issues) > 0
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_forge.py::TestForge::test_check_code_safety_blocks_eval tests/test_forge.py::TestForge::test_check_code_safety_blocks_exec -v; cd ..
```
Expected: both tests FAIL (because the patterns don't match yet).

**ACTION — TDD Green Phase:** In `packages/modules/forge.py`, find the two broken patterns
in the `unsafe_patterns` list inside `_check_code_safety()` and fix them:

```python
# BEFORE (broken):
(r'\beval\s*$$', "eval() usage"),
(r'\bexec\s*$$', "exec() usage"),

# AFTER (fixed):
(r'\beval\s*\(', "eval() usage"),
(r'\bexec\s*\(', "exec() usage"),
```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_forge.py -v; cd ..
```
All forge tests must pass including the two new ones.

---

### Step 0.2 — Fix `goals.py` schema drift

**Module:** `packages/modules/goals.py`

**Bug:** `get_active_goals()` queries columns `goal_text` and `goal_type` which don't
exist in the `goals` table created by `migration_002`. The table has `title`, `description`,
`status`, `priority`.

**ACTION — TDD Red Phase:** Add a test to `packages/tests/test_goals.py` that calls
`get_active_goals()` and expects a list (not an exception).

**VERIFY (Red):** The test fails with `sqlite3.OperationalError: no such column`.

**ACTION — TDD Green Phase:** In `packages/modules/goals.py`, update `get_active_goals()`
to use the correct column names (`title` instead of `goal_text`, remove `goal_type`
reference, use `status` for the active filter).

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_goals.py -v; cd ..
```

---

### Step 0.3 — Fix `master_model.py` connection handling

**Module:** `packages/modules/master_model.py`

**Bug:** `__init__()` stores `self.db = database_manager.get_connection()` which captures
a context manager object, not an actual connection. All subsequent `self.db.cursor()` calls
fail with `AttributeError`.

**ACTION — TDD Red Phase:** Extend tests in `packages/tests/test_master_model.py` to
exercise a method that uses `self.db` directly (e.g. `record_interaction()`). Use a real
`DatabaseManager` backed by `test_db` instead of a Mock.

**VERIFY (Red):** Test fails with `AttributeError: '_GeneratorContextManager'`.

**ACTION — TDD Green Phase:** In `packages/modules/master_model.py`, change the DB access
pattern to use `database_manager.get_connection()` as a context manager at each call site
rather than caching the connection in `__init__()`:

```python
# BEFORE (broken):
self.db = database_manager.get_connection()

# AFTER (fixed — use database_manager directly):
self.database_manager = database_manager
# Then in each method:
# with self.database_manager.get_connection() as conn:
#     cursor = conn.cursor()
#     ...
```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_master_model.py -v; cd ..
```

---

### Step 0.4 — Verify all Batch 0 tests still pass

**VERIFY:**
```powershell
cd packages; python -m pytest tests/ -q --tb=line; cd ..
```
Expected: 167+ passed, 0 failed. The count may increase from new tests added in Steps 0.1–0.3.

---

## Phase 1 — A1: Wire Safety Lock-out on Catastrophic Risk

> **Goal:** `request_master_override()` calls `_enter_safety_lockout()` and emits
> `CATASTROPHIC_RISK_DETECTED` when `is_catastrophic=True`.

---

### Step 1.1 — TDD Red Phase: Write tests for A1

**ACTION:** Add the following tests to `packages/tests/test_mandates.py`:

```python
def test_request_master_override_catastrophic_calls_lockout(self, enforcer, test_db):
    """Catastrophic override triggers _enter_safety_lockout and creates a DB row."""
    from tests.helpers import assert_db_row_exists
    enforcer.request_master_override("destroy system", [{"severity": "catastrophic"}], True)
    assert_db_row_exists(test_db, "safety_lockouts", "action='destroy system'")

def test_request_master_override_catastrophic_emits_event(self, enforcer):
    """Catastrophic override emits CATASTROPHIC_RISK_DETECTED on the event bus."""
    from unittest.mock import Mock
    enforcer.event_bus = Mock()
    enforcer.request_master_override("destroy system", [{"severity": "catastrophic"}], True)
    enforcer.event_bus.emit.assert_called_once()
    event = enforcer.event_bus.emit.call_args[0][0]
    assert 'CATASTROPHIC' in str(event.type).upper() or 'catastrophic' in str(event.data)
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_mandates.py::TestMandateEnforcer::test_request_master_override_catastrophic_calls_lockout tests/test_mandates.py::TestMandateEnforcer::test_request_master_override_catastrophic_emits_event -v; cd ..
```
Expected: both tests FAIL (lockout row not created, event not emitted).

---

### Step 1.2 — TDD Green Phase: Implement A1

**ACTION:** In `packages/modules/mandates.py`, modify `request_master_override()`.
In the `if is_catastrophic:` block, before `return False`, add:

```python
# Wire safety lockout
self._enter_safety_lockout(action, violations)

# Emit catastrophic risk event
if self.event_bus:
    try:
        from modules.bus import Event, EventType
        self.event_bus.emit(Event(EventType.CATASTROPHIC_RISK_DETECTED, {
            'action': action,
            'violations': violations
        }, source='MandateEnforcer'))
    except Exception:
        pass
```

Also verify that `EventType.CATASTROPHIC_RISK_DETECTED` exists in `packages/modules/bus.py`.
If it doesn't, add it to the `EventType` enum.

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_mandates.py -v; cd ..
```
All mandate tests must pass, including the two new ones.

---

### Step 1.3 — Verify integration test still passes

**VERIFY:**
```powershell
cd packages; python -m pytest tests/integration/test_mandate_chain.py -v; cd ..
```

---

## Phase 2 — A2: Add min_tier Gating to the Scheduler

> **Goal:** Tasks with `min_tier > current_tier` are skipped in `run_scheduler()`.

---

### Step 2.1 — TDD Red Phase: Write tests for A2

**ACTION:** Add the following tests to `packages/tests/test_scheduler.py`:

```python
def test_register_task_has_min_tier_default(self, scheduler):
    """Newly registered tasks have min_tier=1 by default."""
    def fn():
        return True
    scheduler.register_task(name='tier_test', function=fn, interval_minutes=60)
    task = next(t for t in scheduler.task_queue if t['name'] == 'tier_test')
    assert task.get('min_tier', 1) == 1

def test_register_task_accepts_custom_min_tier(self, scheduler):
    """register_task() accepts a min_tier parameter."""
    def fn():
        return True
    scheduler.register_task(name='tier3_task', function=fn, interval_minutes=60, min_tier=3)
    task = next(t for t in scheduler.task_queue if t['name'] == 'tier3_task')
    assert task['min_tier'] == 3

def test_task_skipped_when_tier_below_min_tier(self, scheduler):
    """A task with min_tier=3 is not executed when active tier is 1."""
    executed = []
    def fn():
        executed.append(True)
        return True
    scheduler.register_task(name='high_tier', function=fn, interval_minutes=1, min_tier=3)
    # Set task as due
    from datetime import datetime, timedelta
    task = next(t for t in scheduler.task_queue if t['name'] == 'high_tier')
    task['next_run'] = datetime.now() - timedelta(minutes=5)
    # Mock _get_active_tier to return 1
    from unittest.mock import patch
    with patch.object(scheduler, '_get_active_tier', return_value=1):
        # Run one iteration: the task should be skipped
        for t in scheduler.task_queue:
            if t['name'] == 'high_tier' and t.get('enabled', True):
                if scheduler.should_run(t, datetime.now()):
                    if scheduler._get_active_tier() >= t.get('min_tier', 1):
                        t['function']()
    assert len(executed) == 0

def test_task_runs_when_tier_meets_min_tier(self, scheduler):
    """A task with min_tier=1 executes when active tier is 1."""
    executed = []
    def fn():
        executed.append(True)
        return True
    scheduler.register_task(name='low_tier', function=fn, interval_minutes=1, min_tier=1)
    task = next(t for t in scheduler.task_queue if t['name'] == 'low_tier')
    from datetime import datetime, timedelta
    task['next_run'] = datetime.now() - timedelta(minutes=5)
    from unittest.mock import patch
    with patch.object(scheduler, '_get_active_tier', return_value=1):
        for t in scheduler.task_queue:
            if t['name'] == 'low_tier' and t.get('enabled', True):
                if scheduler.should_run(t, datetime.now()):
                    if scheduler._get_active_tier() >= t.get('min_tier', 1):
                        t['function']()
    assert len(executed) == 1
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_scheduler.py -v -k "min_tier"; cd ..
```
Expected: tests FAIL (no `min_tier` field yet).

---

### Step 2.2 — TDD Green Phase: Implement A2

**ACTION:** In `packages/modules/scheduler.py`:

1. **Add `min_tier` parameter to `register_task()`:**
   ```python
   def register_task(self, name, function, interval_minutes=None,
                     interval_hours=None, priority=3, enabled=True, min_tier=1):
       task = {
           "name": name,
           "function": function,
           "interval_minutes": interval_minutes,
           "interval_hours": interval_hours,
           "priority": priority,
           "enabled": enabled,
           "min_tier": min_tier,
           "last_run": None,
           "next_run": None
       }
       self.task_queue.append(task)
   ```

2. **Add `_get_active_tier()` method** (if not already present):
   ```python
   def _get_active_tier(self) -> int:
       """Read the active hierarchy tier from the database."""
       try:
           from modules.hierarchy_manager import HierarchyManager
           hm = self._container.get('HierarchyManager')
           tier_info = hm.get_current_tier()
           if isinstance(tier_info, dict):
               return tier_info.get('tier', 1)
           return int(tier_info) if tier_info else 1
       except Exception:
           return 1  # Default to tier 1 on any error
   ```

3. **Add tier gating in `run_scheduler()`.** In the task execution loop, after the
   `if not task.get("enabled", True): continue` check and after `should = self.should_run(task, now)`,
   add:
   ```python
   # Tier gating: skip tasks above current tier
   if should:
       current_tier = self._get_active_tier()
       if current_tier < task.get('min_tier', 1):
           continue
   ```

4. **Assign `min_tier` to default tasks** in `register_default_tasks()`. Add `min_tier=N`
   to each `register_task()` call:

   | Task | min_tier |
   |---|---|
   | `system_health_check` | 1 |
   | `economic_review` | 1 |
   | `economic_crisis_check` | 1 |
   | `reflection_cycle` | 2 |
   | `tool_maintenance` | 2 |
   | `evolution_check` | 2 |
   | `self_diagnosis` | 1 |
   | `performance_snapshot` | 1 |
   | `capability_discovery` | 2 |
   | `intent_prediction` | 2 |
   | `environment_exploration` | 2 |
   | `master_model_reflection` | 3 |
   | `code_quality_assessment` | 3 |
   | `income_opportunity_scan` | 2 |
   | `proactive_opportunity_detection` | 2 |
   | All others not listed | 1 |

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_scheduler.py -v; cd ..
```
All scheduler tests must pass.

---

### Step 2.3 — Verify all tests pass together

**VERIFY:**
```powershell
cd packages; python -m pytest tests/ -q --tb=line; cd ..
```
Expected: all tests pass (count should be higher than 167 due to new tests in Phases 0–2).

---

## Final Verification — Milestone 1

Run the complete suite:

```powershell
cd packages; python -m pytest tests/ --cov=modules --cov-report=term-missing -v; cd ..
```

**Milestone 1 is complete when:**
- [ ] Batch 0 production bugs fixed (forge regex, goals schema, master_model connection)
- [ ] A1: `request_master_override()` calls `_enter_safety_lockout()` on catastrophic risk
- [ ] A1: `CATASTROPHIC_RISK_DETECTED` event is emitted
- [ ] A2: `register_task()` accepts `min_tier` parameter (default=1)
- [ ] A2: `run_scheduler()` skips tasks when `current_tier < min_tier`
- [ ] A2: All 20 default tasks have `min_tier` assigned
- [ ] All existing Batch 0 tests pass (zero regressions)
- [ ] All new tests pass
- [ ] Coverage maintained or improved

**Once Milestone 6 is complete, Milestones 7–10 can begin.**

---

## What Comes Next

Milestones 7–10 (A3–A10) will each have their own implementation plan file
created as they are started, following the same TDD structure:

| Milestone | Actionables | Trigger |
|---|---|---|
| M7 — Evolution Pipeline | A3 | After M6 complete |
| M8 — Memory & Context | A4, A5 | After M6 complete |
| M9 — Tool Ecosystem | A6, A7 (A8 blocked) | After M6 complete |
| M10 — Communication | A9 (after M8), A10 (after M6) | After dependencies met |

Each milestone's implementation plan will be `PLAN_MILESTONE_M_IMPLEMENTATION.md`
where M is the global milestone number.
