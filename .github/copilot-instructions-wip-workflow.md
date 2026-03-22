# WIP Workflow Instructions

This file defines the **repeatable workflow** an AI agent must follow for the full
lifecycle of a batch: from open questions in `docs/WIP.md` through planning, implementation,
and verification.

The workflow has two phases:
- **Phase A — Planning:** Convert WIP items into decisions, a rationale file, a roadmap,
  and a step-by-step implementation plan.
- **Phase B — Implementation:** Execute the plan using TDD, verify completeness, and
  update the roadmap status.

Run each phase in full when triggered. Do not skip steps.

---

## Trigger Conditions

**Phase A** — Run when:
- The master adds new content to `docs/WIP.md` and asks for the workflow to be run, **or**
- `docs/WIP.md` contains items with no `DECISION MADE` block and no corresponding entry
  in any existing `docs/WIP_*_MILESTONES_ROADMAP.md`.

**Phase B** — Run when:
- A roadmap file exists with unchecked items in its milestone checklist, **or**
- The master asks for implementation of a specific batch.

---

## Files Involved

| File | Role | Mutability |
|---|---|---|
| `docs/WIP.md` | Open questions only — no actionables, no decisions | Rewritten each Phase A run |
| `docs/WIP_N_RATIONALE.md` | Decision rationale for batch N — why each choice was made | Created in Phase A, never edited |
| `docs/WIP_N_MILESTONES_ROADMAP.md` | Delivery plan + status tracker for batch N (contains one or more milestones) | Created in Phase A; **status section only** updated in Phase B |
| `docs/PLAN_MILESTONE_M_IMPLEMENTATION.md` | Step-by-step TDD execution instructions for milestone M | One file per milestone; created at the start of Phase B for that milestone |
| `docs/architecture_overview.md` | System structure reference | Read-only during workflow |
| `docs/core_directives.md` | Ethical and operational mandates | Read-only |
| `docs/symbiotic_partner_charter.md` | System charter | Read-only |

> **There is no separate actionables file.** Each roadmap file is fully self-contained:
> it holds both the milestone planning structure and the complete implementation spec
> (files to change, methods, acceptance criteria) for every item in that batch.

---

## Numbering Conventions

### Batches
- Numbered incrementally: 0, 1, 2, ...
- One roadmap file per batch: `WIP_N_MILESTONES_ROADMAP.md`
- One rationale file per batch: `WIP_N_RATIONALE.md`

### Milestones
- Numbered **globally across all batches**: M1, M2, M3, ...
- A batch contains one or more milestones. The numbering continues from the previous batch.
- Example: Batch 0 contains M1–M5, Batch 1 contains M6–M11, Batch 2 starts at M12.
- One implementation plan file per milestone: `PLAN_MILESTONE_M_IMPLEMENTATION.md`

### Actionables
- Numbered **globally across all batches**: A1, A2, A3, ...
- IDs are never reused. Continue from the highest ID in all existing roadmap files.

### Git Branches
- **`wip/M<number>-<slug>`** — human/Copilot-initiated changes (WIP workflow Phase B)
- **`evolution/<timestamp>-<module>`** — AAIA-initiated changes (EvolutionManager)
- Both trigger the same CI pipeline (`test.yml` + `evolution.yml`).
- Planning documents (Phase A outputs) are committed directly to `main`.
- Code changes (Phase B) always go through a branch with CI validation.

---

# Phase A — Planning (WIP → Roadmap → Implementation Plan)

---

## Step 0 — Status Check

Before starting the planning cycle, read the **status section** at the top of every existing
roadmap file to understand current state:

1. For each `docs/WIP_*_MILESTONES_ROADMAP.md`, read the `## Batch N Status` section.
2. Record: which batches are complete, which have open items, which are blocked.
3. Check for production bugs or open items from completed batches that should feed into
   the new planning cycle as inputs.
4. If a previous batch has unchecked milestone items, do **not** start a new Phase A —
   run Phase B for that batch first.

Do not proceed until the status check is complete.

---

## Step 1 — Inventory

Read the following files in order before doing anything else:

1. `docs/WIP.md` — identify every item present (new ideas, pending §items, partial decisions).
2. All existing `docs/WIP_*_MILESTONES_ROADMAP.md` files:
   - Record the **highest roadmap number** (e.g. 2). The new file this run will be `WIP_3_MILESTONES_ROADMAP.md`.
   - Record the **highest actionable ID** across all roadmap files (e.g. A10). New actionables
     this run start at A11.
3. `docs/architecture_overview.md` — understand current module structure.

Do not proceed until all reads are complete.

---

## Step 2 — Codebase Audit (new items only)

For every item in `docs/WIP.md` that is **newly added since the last run**, verify the claim
against the actual codebase before classifying it.

Use these tools:
- `code_search` — find relevant code by concept.
- `get_file` — read specific modules or config files.
- `get_symbols_by_name` — locate class/function definitions.

**Goal:** Confirm whether the problem is real, which files are affected, and whether a
partial implementation already exists. Record findings per item.

Skip auditing items that were already present in the previous version of `WIP.md`.

---

## Step 3 — Classify Each Item

Assign every item in `docs/WIP.md` exactly one classification:

### Class A — DECIDED
The master has provided a clear answer (look for an `ANSWER:` block or explicit statement).
Implementation can begin immediately.

→ Produce actionable items (Step 5). Remove from `WIP.md`.

### Class B — PARTIALLY DECIDED
An approach is chosen but a required sub-detail is still missing. Implementation is
partially unblocked.

→ Produce actionables for the decided part. Keep the unresolved sub-question in `WIP.md`
with a `⚠️ DECISION PARTIALLY MADE` block cross-referencing the blocking detail.

### Class C — PENDING
No answer given yet.

→ Present 2–3 concrete options (Step 4). Keep in `WIP.md` unchanged until master responds.

### Class D — RESOLVED BY DEPENDENCY
Already fully covered by a previous roadmap's actionable.

→ Add a one-line cross-reference note and remove from the main body of `WIP.md`.

---

## Step 4 — Present Options for Class C Items

For every Class C item, output to the master:

```
### [Item title]
**Context:** [1–2 sentence summary from codebase audit]

**Option A — [Name]:** [Description]. Pros: [...]. Cons: [...].
**Option B — [Name]:** [Description]. Pros: [...]. Cons: [...].
**Option C — [Name] (if applicable):** [Description].

**Recommendation:** Option [X] because [reason grounded in audit findings].
```

After presenting all Class C options, **wait for the master to answer** before continuing
to Steps 5–9. Do not write actionables or the roadmap file for Class C items until answers
are received.

---

## Step 5 — Define New Actionables

For every Class A and decided part of Class B, define one or more actionables.

### ID numbering
- Continue from the highest A-ID found across all existing roadmap files.
- If no roadmap files exist, start at A1.
- IDs are **globally sequential across all batches** — never reuse a number.

### Required format for each actionable

```markdown
### A[N] — [Short descriptive title]

[1–2 sentence description of what needs to be built and why.]

**Files to change / create:**
- `path/to/file.py` — `method_name()`: [specific change].
- (Create) `path/to/new_module.py` — [purpose and key methods].

**Acceptance criteria:**
- [Concrete, testable outcome 1.]
- [Concrete, testable outcome 2.]
- [Existing tests pass / no regression.]
```

Rules:
- Every actionable must reference **specific file paths and method names**.
- Never write "update the module" without specifying which method and what change.
- If blocked by a pending §item: add `**Status: BLOCKED — waiting for WIP.md §N.**`
- If it depends on another actionable: add `**Depends on:** A[N] must be complete first.`

---

## Step 5b — Create Rationale File

Before cleaning `WIP.md`, permanently record every decision and its reasoning in a
rationale file. This prevents loss of the "why" when items are removed from `WIP.md`.

**File to create:** `docs/WIP_N_RATIONALE.md` (same N as the roadmap being created).

### Required format

```markdown
# Decision Rationale — Batch [N]
> Permanent record of decisions made during the WIP workflow run that produced
> `WIP_[N]_MILESTONES_ROADMAP.md`. This file is append-only and never edited.
> Date: [YYYY-MM-DD]

---

## §[N] — [Item title from WIP.md]

**Problem:** [1–2 sentence summary of the issue]

**Options considered:**
- **Option A — [Name]:** [Description]
- **Option B — [Name]:** [Description]
- **Option C — [Name]:** [Description] *(if applicable)*

**Decision:** Option [X] — [Name]

**Rationale:** [Why this option was chosen over the alternatives. Reference codebase
audit findings, charter alignment, or practical constraints.]

**Produces:** Actionable A[N] in `WIP_[N]_MILESTONES_ROADMAP.md`

---
```

**Rules:**
- One section per decided item (Class A and Class B decided parts).
- Include all options that were considered, not just the winner.
- If the master provided the decision, state that explicitly.
- Class C items (still pending) are NOT included — they remain in `WIP.md`.

---

## Step 6 — Update `docs/WIP.md`

Rewrite `WIP.md` so it contains **only** undecided (Class C) and partially decided (Class B
sub-details) items. Apply these rules:

1. **Class A** — remove entirely (covered by the new roadmap).
2. **Class B** — keep only the unresolved sub-question with a `⚠️ DECISION PARTIALLY MADE`
   block stating what was decided, which A-ID it produced, and what sub-detail remains.
3. **Class C** — keep unchanged; append `🔲 OPTIONS PRESENTED` block if options were shown.
4. **Class D** — replace with a one-line reference note or remove.

### Required block format — DECISION PARTIALLY MADE (Class B)

```markdown
> ### ⚠️ DECISION PARTIALLY MADE — Sub-detail still required
> **Decided:** [What was chosen].
> **Produces:** Actionable A[N] in `WIP_[N]_MILESTONES_ROADMAP.md`.
> **Remaining open:** [Exact sub-question that must be answered].
```

### Required block format — OPTIONS PRESENTED (Class C)

```markdown
> ### 🔲 OPTIONS PRESENTED — Awaiting master decision
> Options A/B/C presented in workflow run [date].
```

**Verify before proceeding:**
- `WIP.md` contains zero Class A items.
- Every remaining item has a clear "question" or "work needed" statement.
- The file header references the new roadmap file by name.

---

## Step 7 — Determine Roadmap File Number

1. List all files matching `docs/WIP_*_MILESTONES_ROADMAP.md`.
2. Extract numbers (e.g. `WIP_1_` → 1, `WIP_2_` → 2).
3. New file = `docs/WIP_[highest + 1]_MILESTONES_ROADMAP.md`.
4. If no roadmap files exist, create `docs/WIP_1_MILESTONES_ROADMAP.md`.

---

## Step 8 — Create the Roadmap File

Group the **new actionables from this run only** into milestones. Do not re-include
actionables from previous roadmap batches.

### Required file header

```markdown
# Implementation Roadmap — Batch [N]
> Self-contained delivery plan for actionables A[first]–A[last].
> Each milestone is independently deployable and testable.
> For open questions that block some items here, see `docs/WIP.md`.

---

## Batch [N] Status

> Last updated: [YYYY-MM-DD]

| Milestone | Actionable | Description | Files | Tests | Status |
|---|---|---|---|---|---|
| M[N].1 | A[X] | [Description] | [count] | [count] | ⬚ Not started |
| ... | ... | ... | ... | ... | ... |

### Milestone checklist

- [ ] [Verifiable outcome from Definition of Done]
- [ ] [Another outcome]
- [ ] All tests pass (zero failures)

**Status legend:** ⬚ Not started · 🔄 In progress · ✅ Complete · ⛔ Blocked

---
```

> **This status section is the ONLY part of a roadmap file that is updated after
> creation.** It is updated during Phase B (Step 15) as implementation progresses.
> All specification content below the status section is immutable.

### Milestone grouping rules (priority order)

1. **Critical bugs and safety fixes first** — broken safety mechanisms go in Milestone 1.
2. **Dependency order** — if A-N depends on A-M they must be in the same or later milestone.
3. **Thematic coherence** — items touching the same subsystem belong in the same milestone.
4. **Blocked items last** — any item blocked by a pending WIP §item goes in the final
   milestone, clearly marked `⛔ BLOCKED`.

### Required milestone format

```markdown
## Milestone [N] — [Theme Name]
> **Goal:** [One sentence describing what this milestone achieves.]

| # | Actionable | Effort | Depends On |
|---|---|---|---|
| A[N] | [Title] | [XS/S/M/L] | [— or A-N or M-N] |

**Delivery sequence:**
1. [First sub-task and why it comes first.]
2. [Next sub-task.]

### A[N] — [Title]
[Full actionable detail: description, files to change, acceptance criteria — same format as Step 5]

---

**Milestone [N] — Definition of done:**
- [Verifiable outcome 1.]
- [Verifiable outcome 2.]
```

### Required summary view (end of roadmap file)

```markdown
## Summary View

[ASCII dependency tree showing milestone order, blocked items, and inter-milestone links]

---

## Effort Legend

| Size | Approximate scope |
|---|---|
| XS | < 20 lines, 1 file |
| S | < 100 lines, 1–2 files |
| M | < 300 lines, 2–4 files + tests |
| L | > 300 lines or architectural change |
```

---

## Step 8b — Create Implementation Plan (per milestone)

Implementation plans are created **one per milestone**, not one per batch. This keeps
each plan focused, allows it to be written when the milestone's dependencies are met,
and avoids stale instructions for later milestones.

**File naming:** `docs/PLAN_MILESTONE_M_IMPLEMENTATION.md` where M is the **global**
milestone number (see Numbering Conventions).

During Phase A, create the implementation plan for the **first milestone** in the batch
(the one with no dependencies). Plans for subsequent milestones are created at the start
of Phase B when their dependencies are met.

### Required structure

1. **Status pointer** — one-line summary linking to the roadmap for authoritative status.
2. **Rules** — constraints that apply to every step (no real LLM calls in tests, etc.).
3. **One numbered step per deliverable** — each step has:
   - ACTION: exactly what to create or change
   - VERIFY: a command to run and its expected output
4. **TDD ordering within each step:**
   - First: write the test file (define expected behaviour)
   - Then: implement the code that makes the tests pass
   - Finally: verify all tests pass before moving to the next step
5. **Final verification** — a single command that runs the entire suite.

The implementation plan is a **recipe** — it does not track progress. Progress is tracked
in the roadmap file's status section (updated in Phase B, Step 14).

---

## Step 9 — Verify Consistency

Run all checks before finishing:

| Check | Pass condition |
|---|---|
| `WIP.md` is clean | No Class A items remain. Every item has a question or pending block. |
| Rationale file exists | `WIP_N_RATIONALE.md` has one section per decided item. |
| Roadmap is self-contained | Every A-ID has description + files + acceptance criteria inline. |
| Roadmap has status section | Status table and milestone checklist present at the top of the roadmap. |
| Implementation plan exists | `PLAN_MILESTONE_M_IMPLEMENTATION.md` exists for the first milestone in the batch. |
| Milestone numbering is global | New milestones continue from the highest M-number across all existing roadmaps. |
| IDs are sequential | New A-IDs continue from the highest ID in all previous roadmap files. |
| Roadmap covers all new A-IDs | Every new actionable appears in exactly one milestone. |
| Blocked items are explicit | Every blocked actionable names the `WIP.md §` item blocking it. |
| Roadmap number is correct | File is `WIP_[N]_MILESTONES_ROADMAP.md` with N = previous highest + 1. |
| No previous actionables duplicated | New roadmap contains only actionables from this run. |
| Doc consistency | `architecture_overview.md` and `symbiotic_partner_charter.md` have no contradictions with new decisions. |

If any check fails, fix it before completing the workflow.

---

## Step 10 — Output Summary to Master

```
## Phase A Complete — Batch [N]

**Decisions processed:** [count] Class A, [count] Class B
**New actionables created:** A[first]–A[last] ([count] total)
**Files created:**
  - docs/WIP_[N]_RATIONALE.md
  - docs/WIP_[N]_MILESTONES_ROADMAP.md (milestones M[first]–M[last])
  - docs/PLAN_MILESTONE_[first]_IMPLEMENTATION.md (first milestone only)
**WIP.md remaining items:** [count] pending — [list titles]
**Blocked actionables:** [list A-IDs and what blocks them, or "none"]
**Next action:** Run Phase B for milestone M[first].
```

---

# Phase B — Implementation (Implementation Plan → Code → Verified)

Phase B is run **once per milestone**, not once per batch. For each milestone in the
batch (in dependency order):

1. If `PLAN_MILESTONE_M_IMPLEMENTATION.md` does not exist for this milestone, create it
   now (same structure as Step 8b). Read the current module state before writing steps.
2. **Create a `wip/` branch** for the milestone before writing any code:
   ```
   git checkout -b wip/M<number>-<slug>
   ```
   Example: `wip/M8-memory-context`. All code changes in Steps 11–12 happen on this branch.
3. Run Steps 11–14 for this milestone.
4. **Push the branch** and let CI validate:
   ```
   git push origin wip/M<number>-<slug>
   ```
   CI (`test.yml` + `evolution.yml`) runs `py_compile` + `pytest`. On pass: auto-merge to
   `main` and branch deleted. On fail: branch deleted, fix locally and re-push.
5. Run Step 15 (summary) after the branch is merged.
6. Move to the next milestone in the batch.

### Branch naming conventions

| Prefix | Initiated by | Example |
|---|---|---|
| `wip/*` | Human / Copilot (WIP workflow Phase B) | `wip/M8-memory-context` |
| `evolution/*` | AAIA (EvolutionManager via `apply_improvement()`) | `evolution/20250322-router` |

Both namespaces trigger the same CI pipeline. The prefix provides traceability: every
merge commit in the git log shows whether the change was human-directed or autonomous.

---

## Step 11 — TDD: Write Tests First

Follow the implementation plan (`PLAN_MILESTONE_M_IMPLEMENTATION.md`) step by step.
For each step that produces code:

1. **Read** the module(s) to be changed or created.
2. **Write the test file first** — define the expected behaviour as pytest assertions.
3. **Run the tests** — verify they **fail** (red phase). If a test passes before
   implementation, it is not testing new behaviour — fix or remove it.
4. **Commit the test files** before implementing the code (optional but recommended for
   git history clarity).

**Rules:**
- Never make real LLM calls in tests — always use `Mock()`.
- Never connect to a real database — always use the `test_db` fixture.
- One test function = one behaviour.
- Use descriptive names: `test_check_action_blocks_harmful_action`, not `test_1`.

---

## Step 12 — Implement Code Changes

For each step in the implementation plan:

1. **Implement the minimum code** to make the failing tests from Step 11 pass.
2. **Run the test suite** after each change: `cd packages; python -m pytest tests/ -q`
3. **Fix any failures** before moving to the next step.
4. **Do not skip the VERIFY block** in the implementation plan — run the exact command
   shown and confirm the expected output.

**If a test reveals a production bug:**
- Document it in the roadmap's "Production bugs found" section.
- Work around it in the test (mock, skip, or use an alternative assertion).
- Do NOT fix the production bug unless it is in scope for the current batch.

---

## Step 13 — Verify Implementation Completeness

After all steps in the implementation plan are done:

1. **Run the full test suite:**
   ```powershell
   cd packages; python -m pytest tests/ -v --tb=short
   ```
   All tests must pass (zero failures).

2. **Run coverage measurement:**
   ```powershell
   cd packages; python -m pytest tests/ --cov=modules --cov-report=term-missing -q
   ```

3. **Check the implementation plan step by step:**
   - Walk through every step in `PLAN_MILESTONE_N_IMPLEMENTATION.md`.
   - For each step, confirm the output file exists and the VERIFY command passes.
   - If any step was missed, implement it now.

4. **Check the roadmap acceptance criteria:**
   - For every actionable in the roadmap, verify each acceptance criterion is met.
   - Record any criterion that is NOT met and explain why (blocked, deferred, or
     production bug).

---

## Step 14 — Update Roadmap Status

Update **only the status section** at the top of `WIP_N_MILESTONES_ROADMAP.md`:

1. **Update the status table** — change each milestone status from `⬚ Not started` to
   `✅ Complete`, `⛔ Blocked`, or leave specific notes.
2. **Check off milestone checklist items** — change `[ ]` to `[x]` for items that are met.
   Leave unchecked items with a `← **not yet**` note explaining what remains.
3. **Add a "Production bugs found" section** if any bugs were discovered during testing.
4. **Update the `Last updated` date.**
5. **Update the implementation plan's status pointer** (the one-line summary at the top
   of `PLAN_MILESTONE_N_IMPLEMENTATION.md`).

---

## Step 15 — Output Implementation Summary to Master

```
## Phase B Complete — Batch [N]

**Tests:** [total] passed, [failed] failed
**Coverage:** [aggregate]% ([critical modules]% critical, [standard]% standard)
**Milestones completed:** [count]/[total]
**Production bugs found:** [count] — [list or "none"]
**Unchecked acceptance criteria:** [list or "all met"]
**CI status:** [passing/failing]
```

---

## Invariants (Never Violate)

1. **`WIP.md` contains only undecided questions.** No actionables, no completed decisions.
2. **Roadmap specification content is immutable.** Only the status section at the top may
   be updated (during Phase B, Step 14). Never edit milestone specs or actionable details.
3. **One roadmap file per workflow run.** Do not split into multiple files in a single run.
4. **Actionable IDs are globally unique and sequential.** Check all previous roadmap files.
5. **Every actionable names specific files and methods.** No vague "update the module" entries.
6. **Every roadmap file is fully self-contained.** No cross-referencing a separate actionables file.
7. **Blocked items are always traced to their blocker.** State the exact `WIP.md §` item.
8. **Do not invent decisions.** Class C items stay pending until the master answers.
9. **Rationale files are append-only.** Never edit or delete a `WIP_N_RATIONALE.md`.
10. **TDD ordering is mandatory.** Tests are written before implementation code in Phase B.
11. **Every code change must pass the full test suite.** Do not proceed with a failing suite.
12. **Milestone numbers are globally sequential.** Check all previous roadmap files for the highest M-number. New milestones continue from there.
13. **One implementation plan per milestone.** Each milestone gets its own `PLAN_MILESTONE_M_IMPLEMENTATION.md`. Do not combine multiple milestones into one plan file.

---

## Quick-Reference Checklist

```
Phase A — Planning
[ ] Step 0   — Status check: read all existing roadmap status sections
[ ] Step 1   — Read WIP.md, all existing roadmap files, architecture_overview.md
[ ] Step 2   — Audit new items against codebase
[ ] Step 3   — Classify all items (A/B/C/D)
[ ] Step 4   — Present options for Class C items; wait for master answers
[ ] Step 5   — Define new actionables (continuing A-ID sequence)
[ ] Step 5b  — Create WIP_N_RATIONALE.md (decisions + reasoning)
[ ] Step 6   — Rewrite WIP.md (pending items only)
[ ] Step 7   — Determine next roadmap number N
[ ] Step 8   — Create WIP_N_MILESTONES_ROADMAP.md (with status section; global M-numbering)
[ ] Step 8b  — Create PLAN_MILESTONE_M_IMPLEMENTATION.md (first milestone only)
[ ] Step 9   — Verify consistency (all checks)
[ ] Step 10  — Output Phase A summary to master

Phase B — Implementation (repeat per milestone in dependency order)
[ ] Create PLAN_MILESTONE_M_IMPLEMENTATION.md if not yet created
[ ] git checkout -b wip/M<number>-<slug>
[ ] Step 11  — TDD: Write tests first (red phase — tests must fail)
[ ] Step 12  — Implement code changes (green phase — tests must pass)
[ ] Step 13  — Verify implementation completeness (all plan steps + acceptance criteria)
[ ] Step 14  — Update roadmap status section
[ ] git push origin wip/M<number>-<slug> → CI validates → auto-merge
[ ] Step 15  — Output Phase B summary to master (after merge)
[ ] --- Repeat for next milestone ---
```
