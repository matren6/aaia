# Implementation Plan — Milestone 9: Tool Ecosystem
> Step-by-step TDD instructions for `WIP_1_MILESTONES_ROADMAP.md` Milestone 9 (A6, A7).
> A8 is BLOCKED (§2) and excluded from this plan.

---

## Before You Start

### Prerequisites
- Milestone 8 complete — 221 tests passing.
- A8 is blocked — do NOT implement permission tiers.

### Rules
1. **TDD: tests first.** Every change starts with a failing test.
2. **Flask Blueprint tests use Flask's test client** — no real HTTP server needed.
3. **Never make real LLM calls** — mock `ModelRouter.generate()`.
4. **One test function = one behaviour.**

---

## A6 — Minimal Tool API

### Step 1 — TDD Red: Tests for `tool_api.py` Blueprint
Create `packages/tests/test_tool_api.py` with tests for all 4 endpoints.

### Step 2 — TDD Green: Implement `tool_api.py`
Create `packages/modules/tool_api.py` Flask Blueprint with POST /log, POST /llm,
GET /goals, POST /transaction.

### Step 3 — Register Blueprint in `web_server.py`
Add the tool_api Blueprint under `/tool_api/` prefix in `_register_routes()`.

### Step 4 — Inject TOOL_API_URL in sandbox scripts
In `forge.py` `_create_sandbox_script()`, add `TOOL_API_URL` env var.

---

## A7 — Persistent Tool State Store

### Step 5 — TDD Red: Tests for ToolState injection
Test that `_wrap_tool_code()` injects a `ToolState` helper and that state persists.

### Step 6 — TDD Green: Implement ToolState in `_wrap_tool_code()`
Inject `ToolState` class into wrapped tool code. Reads/writes `tools/state/<name>.json`.

### Step 7 — Safety check: whitelist own state file
Update `_check_code_safety()` to allow `tools/state/` access for the tool's own file.

### Step 8 — Ensure `tools/state/` directory at startup
Update `setup.py` to create the directory.

---

## Step 9 — Full Suite Verification
Run all tests. Update roadmap.
