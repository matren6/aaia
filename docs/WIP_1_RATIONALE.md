# Decision Rationale — Batch 1
> Permanent record of decisions made during the WIP workflow run that produced
> `WIP_1_MILESTONES_ROADMAP.md`. This file is append-only and never edited.
> Date: 2025-03-21 (reconstructed retroactively — Batch 1 was planned before
> the rationale file workflow step existed)

---

## A1 — Wire safety lock-out on catastrophic risk

**Problem:** `_enter_safety_lockout()` is fully implemented in `mandates.py` but never
called. `request_master_override()` returns `False` on catastrophic risk and exits
silently — no lockout record, no event emitted. The safety system is implemented but
not wired.

**Options considered:**
- **Option A — Wire the existing method:** Add a call to `_enter_safety_lockout()` and
  an EventBus publish in `request_master_override()` before `return False`.
- **Option B — Redesign the lockout system:** Build a new `SafetyLockoutManager` module
  with persistent state and acknowledgement flow.

**Decision:** Option A — Wire the existing method.

**Rationale:** The lockout implementation already exists and is well-structured. The only
gap is a single missing call site. Option B would over-engineer a problem that requires
~10 lines of wiring. The existing `_enter_safety_lockout()` method handles DB persistence,
logging, and error recovery.

**Produces:** Actionable A1 in `WIP_1_MILESTONES_ROADMAP.md`

---

## A2 — Add min_tier gating to the scheduler

**Problem:** All 20 scheduler tasks run regardless of the active hierarchy tier. Tier 3/4
tasks (reflection, capability discovery, evolution) execute even when the system is in
Tier 1 survival mode, wasting resources during economic crises.

**Options considered:**
- **Option A — Add `min_tier` field to each task:** Simple gating in `run_scheduler()`
  that skips tasks when `current_tier < task.min_tier`.
- **Option B — Priority-based dynamic scheduling:** Rewrite the scheduler to use a
  weighted priority system where tier affects task weight rather than hard-gating.
- **Option C — Separate task lists per tier:** Maintain distinct task queues per tier,
  switching between them on tier transitions.

**Decision:** Option A — Add `min_tier` field.

**Rationale:** The scheduler already has a `priority` field and `enabled` flag. Adding
`min_tier` follows the same pattern with minimal code change. Option B requires a
significant rewrite for a marginal benefit. Option C creates maintenance burden (20 tasks
× 4 tiers). The `EconomicCrisisHandler` already pauses expensive tasks during crises;
`min_tier` complements this by preventing them from starting in the first place.

**Produces:** Actionable A2 in `WIP_1_MILESTONES_ROADMAP.md`

---

## A3 — Git-branch evolution workflow

**Problem:** `NixAwareSelfModification.modify_module()` is a stub that returns `True`
without writing any code. The charter's core promise — autonomous self-improvement — is
not implemented. The evolution pipeline plans improvements but cannot apply them.

**Options considered:**
- **Option A — Direct file modification on main:** Write changes directly to module files
  on the main branch. Rollback via backup/restore.
- **Option B — Git-branch pipeline:** Each improvement is committed to an `evolution/*`
  feature branch, tested via CI, and merged only on green. Rollback is automatic branch
  deletion.
- **Option C — Pull request workflow:** Create PRs instead of direct merges, requiring
  master approval for each change.

**Decision:** Option B — Git-branch pipeline.

**Rationale:** Option A risks corrupting the running system on failure. Option C requires
human review for every autonomous change, defeating the autonomy purpose. Option B
provides safety (changes are isolated until CI passes) while maintaining autonomy (merge
is automatic on green). The charter explicitly describes this model in §5.

**Produces:** Actionable A3 in `WIP_1_MILESTONES_ROADMAP.md`

---

## A4 — ChromaDB vector memory

**Problem:** All knowledge retrieval is keyword-based SQLite queries. The system cannot
find semantically related past actions, lessons, or traits without exact keyword matches.
This limits the quality of context provided to LLM calls.

**Options considered:**
- **Option A — SQLite FTS5:** Add full-text search indexes to existing tables. No new
  dependency; limited to keyword/phrase matching.
- **Option B — ChromaDB:** Dedicated vector database with embedding-based semantic search.
  New dependency; enables "find actions similar to X" without keyword overlap.
- **Option C — pgvector:** PostgreSQL with vector extension. Most capable but requires
  replacing SQLite entirely.

**Decision:** Option B — ChromaDB.

**Rationale:** FTS5 is keyword-based — it cannot find "improve error handling" when the
stored action says "add try/except to parser". ChromaDB provides true semantic similarity
with minimal operational overhead (embedded, file-based persistence). pgvector requires
a PostgreSQL server, which contradicts the single-process design. ChromaDB's Python API
is well-documented and supports persistent storage.

**Produces:** Actionable A4 in `WIP_1_MILESTONES_ROADMAP.md`

---

## A5 — ContextBuilder middleware

**Problem:** LLM calls receive no context about the system's current state. Each call
starts from zero, unaware of the active tier, balance, goals, or recent actions. This
produces generic responses that ignore the system's situation.

**Options considered:**
- **Option A — Inline context in each module:** Each module that calls the LLM assembles
  its own context string. Maximum customisation; high duplication.
- **Option B — ContextBuilder middleware:** A single module that assembles a compact
  context block, injected into every LLM call via `ModelRouter`. Consistent context;
  single point of maintenance.

**Decision:** Option B — ContextBuilder middleware.

**Rationale:** 40+ prompt templates exist. Adding context logic to each module would
create 40+ duplicated context-assembly blocks. A centralised builder ensures consistency,
enforces token budgets, and can be extended with per-category payloads (§1) later.

**Note:** Ships with a minimal default payload. Full per-category payloads are blocked
by WIP.md §1 (context taxonomy).

**Produces:** Actionable A5 in `WIP_1_MILESTONES_ROADMAP.md`

---

## A6 — Minimal Tool API (localhost callback)

**Problem:** Sandboxed tools execute in subprocess isolation but have no way to interact
with AAIA's core services (logging, LLM, goals, economics). Tools are compute-only —
they cannot participate in the system's knowledge or economy.

**Options considered:**
- **Option A — Direct module import in sandbox:** Allow tools to import AAIA modules.
  Breaks sandbox isolation entirely.
- **Option B — Localhost HTTP API:** A Flask Blueprint on `127.0.0.1:5001` that tools
  can call via HTTP. Maintains process isolation while enabling service access.
- **Option C — Unix socket IPC:** Lower overhead than HTTP but platform-specific and
  harder to debug.

**Decision:** Option B — Localhost HTTP API.

**Rationale:** HTTP is universally understood, debuggable with curl, and works with any
language a tool might be written in. The Flask app already exists (`web_server.py`), so
adding a Blueprint is minimal effort. Localhost binding prevents external access. Option A
would make every tool a potential attack vector against the entire system.

**Produces:** Actionable A6 in `WIP_1_MILESTONES_ROADMAP.md`

---

## A7 — Persistent tool state store

**Problem:** Tools lose all state between executions. A tool that counts invocations,
caches results, or maintains a work queue must start from scratch every time.

**Decision:** Scoped JSON key-value store per tool in `tools/state/<tool_name>.json`.

**Rationale:** JSON files are human-readable, debuggable, and require no additional
dependencies. Scoping by tool name prevents cross-tool state access. The safety check
in `_check_code_safety()` enforces path isolation.

**Produces:** Actionable A7 in `WIP_1_MILESTONES_ROADMAP.md`

---

## A9 — Epistemic uncertainty: confidence field

**Problem:** The system presents all AI outputs with equal certainty. A highly ambiguous
command interpretation and a clear one look identical. This violates the charter's
Veracity mandate — transparent reasoning requires expressing uncertainty.

**Decision:** Add a `CONFIDENCE: <0.0-1.0>` line to structured AI outputs. Below 0.6,
flag the result as uncertain.

**Rationale:** The confidence field is the simplest mechanism that satisfies the Veracity
mandate. The 0.6 threshold is conservative — it flags roughly the bottom third of
responses. The field is additive (existing callers ignore it until they opt in).

**Produces:** Actionable A9 in `WIP_1_MILESTONES_ROADMAP.md`

---

## A10 — NOSTR notification integration

**Problem:** `DIALOGUE_PENDING` events are stored in the database but never reach the
master. The system waits passively for the master to check the dashboard. High-priority
events (catastrophic risk, economic crisis, evolution failures) go unnoticed.

**Options considered:**
- **Option A — Email notifications:** SMTP integration. Universally supported but requires
  an email server or third-party service, and emails are often delayed or filtered.
- **Option B — Webhook to messaging platform:** Slack, Discord, or Telegram bot. Requires
  a platform account and API key tied to a centralised service.
- **Option C — NOSTR encrypted DMs:** Decentralised, censorship-resistant, no account
  registration required. Master receives NIP-04 encrypted messages on any NOSTR client.

**Decision:** Option C — NOSTR.

**Rationale:** NOSTR aligns with the system's autonomy principles — no dependency on a
centralised service that could ban the account or change its API. The master already uses
NOSTR. NIP-04 encryption ensures message privacy. The `pynostr` library is lightweight.
System starts cleanly when NOSTR is disabled (graceful degradation).

**Produces:** Actionable A10 in `WIP_1_MILESTONES_ROADMAP.md`

---

## §16 — TDD strategy (cross-cutting decision affecting all actionables)

**Problem:** Every Batch 1 actionable modifies core modules that had no tests before
Batch 0. Without test-first development, changes risk breaking existing functionality
and the CI gate (A3) becomes meaningless.

**Decision:** Option C — Hybrid TDD. Batch 0 created the test foundation. Each Batch 1
actionable extends tests BEFORE implementing changes (red → green → verify).

**Rationale:** Documented in WIP.md §16 `DECISION MADE` block. The decision was made
before Batch 1 planning but applies retroactively — the roadmap's acceptance criteria
must include "tests written and passing" for every actionable.

**Produces:** Updated acceptance criteria across all A1–A10 actionables.
