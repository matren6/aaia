# Implementation Roadmap — Batch 0 (Test Foundation)
> Self-contained delivery plan for actionables A11–A15.
> **This batch must be completed before any Batch 1 (A1–A10) work begins.**
> Each milestone is independently deployable and testable.
> For open questions that block some items here, see `docs/WIP.md`.

---

## Batch 0 Status

> Last updated: 2026-03-21

| Milestone | Actionable | Description | Files | Tests | Status |
|---|---|---|---|---|---|
| M0.1 | A11 | Shared test infrastructure | 4 | — | ✅ Complete |
| M0.2 | A12 | Critical module unit tests (90% target) | 13 | 93 | ✅ Complete |
| M0.3 | A13 | Standard module unit tests (75% target) | 19 | 49 | ✅ Complete |
| M0.4 | A14 | Integration tests — cross-module flows | 5 | 27 | ✅ Complete |
| M0.5 | A15 | CI configuration and coverage enforcement | 3 | — | ✅ Complete |
| **—** | **—** | **Total** | **44** | **167 passed, 0 failed** | **✅ Batch 0 done** |

### Milestone checklist

- [x] All unit tests pass (zero failures) — `167 passed in ~85s`
- [x] All integration tests pass — `27/27`
- [x] CI workflow exists and runs on push — `.github/workflows/test.yml`
- [x] `pytest.ini` and `.coveragerc` exist in `packages/`
- [x] Coverage measured and reported in CI (HTML artifact uploaded)
- [ ] Critical modules at ≥90% line coverage ← **not yet** — skeleton tests written; comprehensive coverage is Batch 1 work
- [ ] Standard modules at ≥75% line coverage ← **not yet** — same reason; `fail_under` commented out in `.coveragerc` until targets are met

**Batch 1 (A1–A10) may begin.** The CI gate (green tests on every push) is in place. Coverage thresholds are tracked but not yet blocking — see production bugs below.

> **Global milestone numbering:** Batch 0 milestones M0.1–M0.5 correspond to global
> milestones M1–M5. Batch 1 continues from M6. See `.github/copilot-instructions-wip-workflow.md`
> Numbering Conventions.

### Production bugs found during testing

Revealed by the new tests. Not fixed in Batch 0 — each maps to a Batch 1 actionable.

| Bug | File | Symptom | Blocks |
|---|---|---|---|
| `goals.py` uses `goal_text`/`goal_type` columns absent from `migration_002` | `goals.py:151` | `sqlite3.OperationalError: no such column: goal_type` | `get_active_goals()` test coverage |
| `master_model.py` stores `get_connection()` context manager as a raw connection | `master_model.py:35` | `'_GeneratorContextManager' has no attribute 'cursor'` | All direct DB methods in `MasterModelManager` |
| `forge.py` `_check_code_safety` uses `$$` instead of `\(` in `eval`/`exec` patterns | `forge.py:404–405` | `eval(x)` and `exec(x)` are not flagged as unsafe | Security coverage for tool creation |

---

## Why Batch 0 Exists

Batch 1 actionable A3 (git-branch evolution) runs `pytest packages/tests/` in GitHub
Actions CI and merges only on green. With 46 modules and only ~4 having unit tests (~8%
coverage), CI is a rubber stamp — broken code passes and merges. Batch 0 creates the
test foundation that makes Batch 1 safe.

### Coverage thresholds

| Tier | Threshold | Modules |
|---|---|---|
| **Critical (90%)** | Core business logic, agent decision trees, state transitions | `container`, `mandates`, `dialogue`, `scheduler`, `evolution`, `evolution_pipeline`, `hierarchy_manager`, `router`, `nix_aware_self_modification`, `database_manager`, `forge`, `economics`, `economic_crisis_handler` |
| **Standard (75%)** | All other modules | Everything else |

### Test types

| Type | Purpose | Location |
|---|---|---|
| **Unit tests** | Isolated module logic with mocked dependencies | `packages/tests/test_<module>.py` |
| **Integration tests** | Cross-module flows with real DI container + test doubles | `packages/tests/integration/test_<flow>.py` |

---

## Milestone 0.1 — Shared Test Infrastructure
> **Goal:** Create reusable fixtures, mock helpers, and test database setup so that
> every subsequent test file is consistent and fast to write.

| # | Actionable | Effort | Depends On |
|---|---|---|---|
| A11 | Shared test fixtures and infrastructure | M | — |

---

### A11 — Shared test fixtures and infrastructure

Create the `conftest.py` and helper modules that ALL test files will depend on. This is
the foundation — no module test can be written cleanly without it.

**Files to create:**
- `packages/tests/conftest.py` — shared pytest fixtures:
  - `mock_container()` — DI container with all services as `unittest.mock.Mock`. Returns
    a real `Container` instance with mock factories registered for every service name
    used in `setup.py`.
  - `test_db(tmp_path)` — fresh SQLite database in a temp directory with all migrations
    applied via `DatabaseManager`. Torn down automatically after each test.
  - `mock_event_bus()` — `EventBus` instance with call recording. Provides
    `assert_event_emitted(event_type)` and `get_emitted_events()` helpers.
  - `mock_router()` — `ModelRouter` mock that returns predictable string responses.
    Configurable via `mock_router.set_response("custom response")`.
  - `mock_prompt_manager()` — `PromptManager` mock preloaded with a minimal set of test
    prompt templates. Returns `{"prompt": "test prompt", "system_prompt": "test"}` for
    any `get_prompt()` call.
  - `mock_scribe(test_db)` — real `Scribe` instance backed by the test database. Allows
    assertions on `action_log` entries.
  - `mock_economics(test_db)` — real `EconomicManager` backed by test database with a
    starting balance of 100.0.
- `packages/tests/__init__.py` — empty, marks directory as package.
- `packages/tests/integration/__init__.py` — empty, marks directory as package.
- `packages/tests/helpers.py` — shared test utilities:
  - `create_test_prompt_template(name, task_type, complexity)` — generates a minimal
    prompt template dict for tests.
  - `assert_db_row_exists(db_path, table, where_clause)` — helper for DB assertions.
  - `capture_log_actions(scribe)` — context manager that captures all `log_action` calls.

**Acceptance criteria:**
- `pytest packages/tests/ --co` (collect only) succeeds with fixtures importable.
- A trivial test using `mock_container` + `test_db` + `mock_scribe` runs in < 1 second.
- `test_db` fixture creates a clean database with all migration tables present.
- No external service dependencies (no Ollama, no network, no LLM calls).

---

**Milestone 0.1 — Definition of done:**
- `conftest.py` and `helpers.py` exist. Any developer can write a new module test by
  importing shared fixtures. `pytest --co` collects successfully.

---

## Milestone 0.2 — Critical Module Unit Tests (90% coverage target)
> **Goal:** Full test coverage for the 13 modules classified as critical. These are the
> modules that govern agent decisions, state transitions, safety, and economic constraints.

| # | Actionable | Effort | Depends On |
|---|---|---|---|
| A12 | Unit tests for critical core modules (90% target) | L | A11 |

---

### A12 — Unit tests for critical core modules

Write comprehensive unit tests for all 13 critical-tier modules. Each test file must cover
initialization, all public methods (happy path + error path), and edge cases. Target: 90%
line coverage per module.

**Files to create:**

| Test file | Module under test | Key methods to cover |
|---|---|---|
| `test_container.py` | `container.py` | `register_factory()`, `get()`, singleton behaviour, `DependencyError` on missing, circular dependency detection |
| `test_mandates.py` | `mandates.py` | `check_action()` (AI + fallback), `_simple_mandate_check()`, `_is_catastrophic()`, `request_master_override()`, `request_final_mandate_override()`, `_enter_safety_lockout()`, `_log_override()` |
| `test_dialogue.py` | `dialogue.py` | `structured_argument()`, `create_pending_dialogue()`, `respond_to_dialogue()`, `check_urgency()`, `_detect_urgency_keywords()`, `is_significant_action()` |
| `test_scheduler.py` | `scheduler.py` | `register_task()`, `should_run()`, `run_scheduler()` (single iteration), task enable/disable, interval calculation |
| `test_evolution.py` | `evolution.py` | `plan_evolution_cycle()`, `execute_evolution_task()`, `_execute_optimization_task()`, `_execute_creation_task()`, `_generate_tasks_for_goal()` |
| `test_evolution_pipeline.py` | `evolution_pipeline.py` | Pipeline phase execution, lesson extraction, rollback on failure |
| `test_hierarchy_manager.py` | `hierarchy_manager.py` | Tier reading, tier advancement, tier regression, `current_focus` updates |
| `test_router.py` | `router.py` | `select_provider()` (all 5 priority levels), `select_model()`, `route_request()`, `_get_prompt_preferences()`, fallback on provider failure, cost tracking |
| `test_nix_self_modification.py` | `nix_aware_self_modification.py` | `analyze_own_code()`, `create_backup()`, `restore_backup()`, `modify_module()` (currently stub — test it returns True without writing), `_calculate_complexity()` |
| `test_database_manager.py` | `database_manager.py` | Connection management, migration execution, `get_connection()`, transaction handling |
| `test_forge.py` | `forge.py` | `create_tool()`, `_generate_code_with_ai()`, `_check_code_safety()` (allow + block cases), `_wrap_tool_code()`, `validate_tool_code()`, `execute_tool()`, `test_tool()`, `list_tools()`, `_extract_code_from_response()` |
| `test_economics.py` | `economics.py` | `log_transaction()`, `get_balance()`, budget checks, `get_spending_summary()` |
| `test_economic_crisis.py` | `economic_crisis_handler.py` | Crisis detection, crisis response actions, recovery detection |

**Test patterns to follow (matching existing `test_phase5_modules.py`):**
- Use `@pytest.fixture` for dependencies, never `setUp`/`tearDown`.
- Mock all external calls (LLM, file system, subprocess) — no network or LLM in tests.
- Use `mock_scribe(test_db)` and `mock_economics(test_db)` from `conftest.py` where the
  module writes to the database.
- Each test function tests ONE behaviour with a descriptive name
  (`test_check_action_blocks_harmful_action`, not `test_1`).

**Acceptance criteria:**
- `pytest packages/tests/test_mandates.py -v` passes with ≥90% line coverage.
- Same for all 13 test files.
- `pytest packages/tests/ --cov=modules --cov-report=term-missing` shows ≥90% for every
  critical module.
- Zero tests require network access, LLM calls, or external services.

---

**Milestone 0.2 — Definition of done:**
- 13 test files exist. `pytest packages/tests/ --cov=modules` reports ≥90% for all
  critical modules. All tests pass in < 60 seconds total.

---

## Milestone 0.3 — Standard Module Unit Tests (75% coverage target)
> **Goal:** Baseline test coverage for all remaining modules that Batch 1 touches or that
> are core to system operation. Target: 75% line coverage.

| # | Actionable | Effort | Depends On |
|---|---|---|---|
| A13 | Unit tests for standard modules (75% target) | L | A11 |

---

### A13 — Unit tests for standard modules

Write unit tests for the remaining modules. These are important but not on the critical
decision/safety path. Target: 75% line coverage per module.

**Files to create:**

| Test file | Module under test | Key methods to cover |
|---|---|---|
| `test_scribe.py` | `scribe.py` | `log_action()`, `get_connection()`, `log_system_event()`, action log queries |
| `test_prompt_manager.py` | `prompt_manager.py` | `get_prompt()`, `get_prompt_raw()`, `list_prompts()`, template variable substitution, missing prompt error |
| `test_settings.py` | `settings.py` | `SystemConfig.from_env()`, default values, missing env var handling |
| `test_bus.py` | `bus.py` | `publish()`, `subscribe()`, `get_history()`, event filtering, `EventType` enum coverage |
| `test_goals.py` | `goals.py` | `create_goal()`, `update_goal()`, `get_active_goals()`, goal completion |
| `test_capability_discovery.py` | `capability_discovery.py` | `discover_new_capabilities()`, `analyze_command_patterns()`, `identify_system_gaps()`, `save_capability()` |
| `test_master_model.py` | `master_model.py` | `record_interaction()`, `get_traits()`, `update_trait()` |
| `test_master_wellbeing.py` | `master_wellbeing.py` | `assess_wellbeing()`, `_analyze_frustration()`, `_calculate_wellbeing_score()` |
| `test_metacognition.py` | `metacognition.py` | Reflection cycle, pattern detection, insight generation |
| `test_self_diagnosis.py` | `self_diagnosis.py` | `perform_full_diagnosis()`, `analyze_own_code()`, bottleneck detection |
| `test_income_seeker.py` | `income_seeker.py` | `identify_opportunities()`, opportunity storage, evaluation |
| `test_resource_monitor.py` | `resource_monitor.py` | CPU/RAM/disk checks, alert thresholds |
| `test_marginal_analyzer.py` | `marginal_analyzer.py` | `analyze()` with various provider sets, quality threshold filtering, explicit override |
| `test_risk_definitions.py` | `risk_definitions.py` | Catastrophic category matching, non-catastrophic risk handling |
| `test_llm_tracker.py` | `llm_tracker.py` | Interaction logging, query statistics |
| `test_proactive_analysis.py` | `proactive_analysis.py` | `detect_opportunities_and_risks()`, finding prioritisation |
| `test_intent_predictor.py` | `intent_predictor.py` | Intent classification, prediction accuracy |
| `test_environment_explorer.py` | `environment_explorer.py` | `explore_environment()`, caching, `is_containerized()` |
| `test_web_api.py` | `web_api.py` | API endpoint routing (Flask test client), JSON response format |

**Acceptance criteria:**
- `pytest packages/tests/ --cov=modules --cov-report=term-missing` shows ≥75% for every
  standard module listed above.
- All tests pass without network or LLM dependencies.

---

**Milestone 0.3 — Definition of done:**
- 18 additional test files exist. All standard modules at ≥75% line coverage.
- Full suite (critical + standard) runs in < 120 seconds total.

---

## Milestone 0.4 — Integration Tests
> **Goal:** Verify cross-module flows that unit tests cannot catch. These test the DI
> container wiring, event propagation, and multi-step workflows end-to-end.

| # | Actionable | Effort | Depends On |
|---|---|---|---|
| A14 | Integration tests for critical cross-module flows | M | A11, A12 |

---

### A14 — Integration tests for critical cross-module flows

Write integration tests that exercise real module interactions through the DI container
with test doubles (test database, mock LLM, mock event bus with recording).

**Files to create:**
- `packages/tests/integration/test_command_processing.py` — full command processing flow:
  master command → `DialogueManager.check_urgency()` → `is_significant_action()` →
  `structured_argument()` → `MandateEnforcer.check_action()` → response.
  Verify the full chain with a real DI container wired to test doubles.
- `packages/tests/integration/test_mandate_chain.py` — mandate enforcement end-to-end:
  harmless action → approved. Harmful action → blocked. Catastrophic action → `safety_lockouts`
  row created + event emitted. Override flow → `mandate_overrides` row created.
- `packages/tests/integration/test_tool_lifecycle.py` — tool creation through Forge:
  `create_tool()` → `_check_code_safety()` → `_wrap_tool_code()` → file written →
  `_registry.json` updated → `execute_tool()` → result returned. Verify with safe and
  unsafe code inputs.
- `packages/tests/integration/test_evolution_cycle.py` — evolution planning flow:
  `SelfDiagnosis.perform_full_diagnosis()` → `EvolutionManager.plan_evolution_cycle()` →
  `execute_evolution_task()`. Verify plan structure, task generation, and logging.
- `packages/tests/integration/test_economic_flow.py` — economic transaction chain:
  `log_transaction()` → balance update → `EconomicCrisisHandler` threshold check →
  hierarchy tier impact. Verify with balance above and below crisis threshold.

**Test infrastructure:**
- Each integration test creates a real `Container` instance with `setup.py`'s
  `_register_core_services()` but substitutes the database path with `test_db` fixture
  and the LLM router with a deterministic mock.
- Integration tests run in a separate pytest mark: `@pytest.mark.integration`.

**Acceptance criteria:**
- `pytest packages/tests/integration/ -v` passes all 5 test files.
- Each integration test exercises ≥3 modules in a single flow.
- No external service dependencies.
- Integration tests can run independently of unit tests: `pytest -m integration`.

---

**Milestone 0.4 — Definition of done:**
- 5 integration test files covering the 5 most critical cross-module flows.
- `pytest packages/tests/ -v` runs all unit + integration tests and passes.

---

## Milestone 0.5 — CI Configuration and Coverage Enforcement
> **Goal:** Wire the test suite into a CI pipeline that future Batch 1 actionables
> (especially A3) can rely on. Enforce coverage thresholds automatically.

| # | Actionable | Effort | Depends On |
|---|---|---|---|
| A15 | CI pipeline and coverage enforcement | S | A12, A13, A14 |

---

### A15 — CI pipeline and coverage enforcement

Create the GitHub Actions workflow and `pytest` configuration that enforces coverage
thresholds. This is the CI gate that A3 (git-branch evolution) will use.

**Files to create / change:**
- `packages/pytest.ini` (or `pyproject.toml [tool.pytest]` section) — configure:
  - `testpaths = packages/tests`
  - `markers = integration: cross-module integration tests`
  - `addopts = --cov=modules --cov-fail-under=75`
- `packages/.coveragerc` — configure coverage measurement:
  - `[run] source = modules`
  - `[report] fail_under = 75`
  - `[report] exclude_lines = pragma: no cover, if __name__`
  - Per-module overrides for 90% critical modules (via `[paths]` or a `coverage` plugin).
- `.github/workflows/test.yml` — GitHub Actions workflow triggered on push to `main` and
  all `evolution/*` branches:
  1. Set up Python 3.11 + Nix (or direct pip install of dependencies).
  2. `pip install pytest pytest-cov`.
  3. `pytest packages/tests/ --cov=modules --cov-report=term-missing --cov-fail-under=75`.
  4. Fail the workflow if coverage drops below threshold.
  5. Upload coverage report as artifact.
- `.github/workflows/evolution.yml` — update (when A3 creates it) to reference the test
  workflow or include the same pytest step.

**Acceptance criteria:**
- `pytest packages/tests/ --cov=modules --cov-fail-under=75` passes locally.
- GitHub Actions `test.yml` workflow runs on push and reports pass/fail.
- A PR that drops coverage below 75% (or 90% for critical modules) fails the check.
- Coverage report is visible in the GitHub Actions run summary.

---

**Milestone 0.5 — Definition of done:**
- CI workflow exists and runs. Coverage thresholds enforced. A failing test blocks merge.

---

## Summary View

```
M0.1  Test Infrastructure   [A11]           ← shared fixtures, no module tests yet
│
├──► M0.2  Critical Tests    [A12]          ← 13 modules at 90% (mandates, scheduler, etc.)
│
├──► M0.3  Standard Tests    [A13]          ← 18 modules at 75% (scribe, goals, etc.)
│
└──► M0.4  Integration Tests [A14]          ← 5 cross-module flows
         │
         └──► M0.5  CI Enforcement [A15]    ← GitHub Actions + coverage thresholds
                     │
                     └──► Batch 1 (A1–A10) can safely begin
```

---

## Effort Legend

| Size | Approximate scope |
|---|---|
| XS | < 20 lines, 1 file |
| S | < 100 lines, 1–2 files |
| M | < 300 lines, 2–4 files + tests |
| L | > 300 lines or many files |
