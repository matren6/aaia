# Open Questions & Pending Decisions
> Items here have **no confirmed decision yet**. Each blocks specific actionables in
> one or more roadmap files until resolved.
>
> Related files:
> - `WIP_0_MILESTONES_ROADMAP.md` — Batch 0 delivery plan: baseline test coverage (A11–A15)
> - `WIP_1_MILESTONES_ROADMAP.md` — Batch 1 delivery plan (A1–A10)

---

## §1 — Context injection: request category taxonomy *(blocks A5 full payload)*

A `ContextBuilder` module has been decided (see `WIP_ACTIONABLES_PENDING.md A5`) and will
ship with a minimal default payload. The full per-category payloads cannot be implemented
until the category taxonomy is defined.

**Question:** What are the request categories and what context does each require?

Candidate categories to define payloads for:

| Category | Likely context needs |
|---|---|
| `evolution_task` | Active tier, diagnosis summary, last evolution outcome, goals |
| `dialogue_analysis` | Master traits, recent interactions, active goals, mandate list |
| `tool_creation` | Capability gaps, recent failed actions, existing tool registry |
| `reflection` | Last 7-day action summary, master traits, wellbeing score |
| `income_reasoning` | Balance, income opportunities, economic trends |
| `health_assessment` | Resource costs, error rates, module health status |

**Work needed before A5 is completed:** For each category, specify which DB fields are
included, the maximum token budget per field, and the priority order when the budget is
exceeded.

---

## §2 — Forge autonomous permission tiers: risk-scoring model *(blocks A8)*

The decision that tools self-assess their permission tier (no master approval) has been made.
The concrete risk-scoring algorithm has not.

**Question:** How does the system score a generated tool's risk level to assign it a
permission tier?

**Inputs to consider for the scoring model:**
- Which stdlib modules the tool imports (`os`, `subprocess`, `pathlib`, `socket`, etc.)
- Whether the tool's stated description matches its actual code behaviour (LLM cross-check)
- Whether the tool's intended file/network targets are within whitelisted scopes
- Whether similar tools have triggered safety audit failures in the past (`tool_performance` table)
- The tool's mandate compliance score from `MandateEnforcer.check_action()`

**Permission tiers to map to:**

| Tier | Allowed imports | Sandbox restrictions |
|---|---|---|
| `pure-compute` | stdlib math, string, json, datetime only | Current restrictions |
| `filesystem-read` | `pathlib`, `os.path`, `open()` read-only | Paths under project root only |
| `filesystem-write` | `open()` write | `tools/` subtree only |
| `shell-execution` | `subprocess` | Command whitelist; mandate check required |

**Work needed:** Define the scoring function: inputs → float 0.0–1.0 → tier mapping.
This can be rule-based, LLM-assisted, or both.

---

## §3 — Income execution: domain and platform selection *(blocks M6)*

`IncomeSeeker` identifies income opportunities but the system cannot act on them. Income
execution requires integrating with at least one external platform. This is a product
decision before it is a technical one.

**Question:** Which domain and platform does AAIA target first for income execution?

**Candidates to evaluate** (against current capabilities: LLM calls, tool creation, web fetch):

| Domain | Platform | Min capability needed |
|---|---|---|
| Content generation | Client API / direct delivery | HTTP POST, structured output |
| Data processing service | Custom endpoint / Gumroad | File I/O, web server exposure |
| Automated reporting | Email delivery / webhook | SMTP or webhook client |
| Freelance task matching | Upwork / Fiverr API | OAuth, task parsing, response formatting |

**Work needed:** Select one domain. Define the minimum viable execution capability
(what the system must be able to do to complete one paid task). Scope becomes M6 actionables.

---

## §4 — Security and threat-defense module *(Tier 1 gap)*

`SelfDiagnosis` monitors module health. There is no active monitoring for host-level threats,
anomalous behaviour, or integrity violations.

**Question:** Where does threat defense live — in AAIA code or in the NixOS host?

**Options:**
- **Option A — Build a `ThreatMonitor` module:** log anomaly scoring on `action_log` patterns,
  detect unexpected processes via `psutil`, file integrity hashing for core modules.
  Runs as a scheduler task every 15 min.
- **Option B — Defer to NixOS host:** configure `auditd` or `fail2ban` at the OS layer.
  Expose their state to `EnvironmentExplorer` so AAIA can read threat status without owning it.
- **Option C — Hybrid:** NixOS handles OS-level threats; AAIA adds a lightweight behavioural
  anomaly detector on its own `action_log` (unexpected action patterns, cost spikes).

---

## §5 — Specialist worker model roster *(charter gap)*

`ModelRouter` selects from 5 providers based on cost and capability tier. There is no
assignment of preferred models per task domain. All task types route through the same pool.

**Question:** Should a `task_type → preferred_model` mapping be added to `LLMConfig`?

**Considerations:**
- Adding the mapping allows, e.g., `coding` tasks to always prefer a code-specialist model
  and `reflection` tasks to prefer a larger reasoning model, subject to budget.
- This conflicts with `MarginalAnalyzer`'s cost-optimisation logic — specialist assignment
  is a capability preference, cost is a separate constraint. They can coexist if the
  specialist preference is treated as a soft hint, not a hard override.
- Requires defining and maintaining a model roster per provider.

---

## §6 — Tool sandbox resource limits on non-Linux hosts *(minor)*

`_set_resource_limits()` in `forge.py` uses `resource.setrlimit` which silently fails on
Windows and non-Linux systems. The tool sandbox then runs without memory or CPU guardrails.

**Question:** Is this acceptable given AAIA targets NixOS exclusively, or should it be
hardened?

**Options:**
- Add an explicit `platform.system()` check and log a `WARNING` when limits cannot be applied.
  No functional change; improves observability.
- Evaluate whether NixOS `cgroups` (via systemd slice) already enforces equivalent limits
  at the OS level, making the Python-level call redundant.

---

## §7 — Decision rationale: how and where is it permanently recorded?

Every time the WIP workflow runs, `WIP.md` is cleaned up and all `DECISION MADE` blocks
are removed. The rationale behind each decision — why ChromaDB over FTS5, why NOSTR over
email, why Option A over B — is permanently lost. The AI agent has no durable record of
why it is the way it is, which risks re-debating settled questions in future workflow runs.

**Question:** What is the format and home for a permanent decision log?

**Options:**
- **Option A — `docs/DECISIONS_LOG.md` append-only file:** each workflow run appends new
  decisions in a standard block (decision title, options considered, rationale, date).
  Chronological, never edited, always growing.
- **Option B — Decision block embedded in each roadmap file:** the rationale for each
  actionable lives in the same roadmap file that contains the actionable spec. Keeps
  context co-located with the plan.
- **Option C — Separate file per batch:** `docs/WIP_N_DECISIONS.md` alongside each
  `WIP_N_MILESTONES_ROADMAP.md`. Keeps batches self-contained.

**Work needed:** Choose a format and update `copilot-instructions-wip-workflow.md` to
add a step between Steps 5 and 6 that writes to the decision log before WIP.md is cleaned.

---

## §8 — Implementation status tracking: how do we know what has been built?

Once a roadmap file is created it is immutable. There is currently no way to record that
A1 is complete, A3 is in progress, or A8 is still blocked. A developer or the AI agent
picking up work has no live view of execution state.

**Question:** Where and how is implementation progress tracked?

**Options:**
- **Option A — `docs/NOW.md` single-file current state:** one file, always rewritten,
  answers three questions: what batch is active, what actionable is next, what is blocked.
  Simple and fast to check; no history.
- **Option B — Status fields inside each roadmap file:** add a `status` column
  (`pending / in-progress / done / blocked`) to each milestone table. The roadmap file
  is the tracker. Breaks the immutability rule but keeps everything in one place.
- **Option C — Companion `docs/WIP_N_MILESTONES_STATUS.md` per batch:** a separate
  file per roadmap that tracks status without mutating the original plan. Immutability
  preserved; requires an extra file per batch.

**Work needed:** Choose an approach. Define who updates it (the AI agent after each
implementation step, or the master manually) and add the update trigger to the
implementation workflow instructions.

---

## §9 — Post-batch retrospective: what do we capture when a batch is complete?

When all actionables in a roadmap batch are done, nothing currently happens. There is no
step to record what was learned, whether estimates were accurate, what deviated from spec,
or what new questions emerged during implementation. This breaks the feedback loop that
should make each batch better than the last.

**Question:** What format and trigger defines a retrospective?

**Options:**
- **Option A — `docs/WIP_N_RETROSPECTIVE.md` per batch:** written by the AI agent when
  all items in batch N are marked complete. Fixed sections: delivered vs. planned, effort
  accuracy, deviations from spec, new WIP items discovered, lessons for future batches.
- **Option B — Retrospective section appended to the roadmap file:** breaks immutability
  but keeps the full story of a batch in one document.
- **Option C — Lessons fed directly into `WIP.md`:** no retrospective document; any
  new questions found during implementation are simply added to WIP.md as new §items
  and processed in the next workflow run.

**Work needed:** Choose a format. Define the trigger condition (who decides a batch is
complete) and add the retrospective step to the post-implementation workflow instructions.

---

## §10 — Implementation workflow: how should the agent implement an actionable?

We have detailed planning instructions (`copilot-instructions-wip-workflow.md`) but no
instructions for the implementation phase itself. When the agent picks up A1 or A3, it
has no workflow to follow — no standard for how to read an actionable spec, apply the
change, verify it, and mark it done.

**Question:** Should a `.github/copilot-instructions-implementation.md` be created?

**Content to cover:**
- How to read and parse an actionable spec from a roadmap file.
- Pre-change checklist: read the target file before editing, check for existing tests,
  verify DI registration requirements, confirm `PromptManager` compliance if LLM is involved.
- Change application: use `replace_string_in_file`, run `py_compile` after each file,
  register new modules in `setup.py`.
- Post-change verification: run `get_errors`, check against acceptance criteria, update
  status tracker.
- How to handle a blocked actionable: do not attempt, log the blocker, move to next item.

**Work needed:** Decide whether this is a single instruction file or split by concern
(e.g. separate file for "adding a new module" vs. "fixing an existing method"). Then
create the file(s) and register them in `copilot-instructions.md`.

---

## §11 — Post-implementation workflow: what does the agent do when a batch is complete?

When all actionables in a batch are marked done, several downstream tasks are currently
unowned: updating `architecture_overview.md` to reflect what was built, checking
`symbiotic_partner_charter.md` for new contradictions, writing the retrospective, and
priming `WIP.md` with any new questions that emerged during implementation.

Without a defined workflow for this phase, these tasks are skipped and the documentation
ecosystem drifts away from the actual system state.

**Question:** Should a `.github/copilot-instructions-post-implementation.md` be created?

**Steps it should define:**
1. Check all actionables in the batch are marked done (or explicitly deferred/blocked).
2. Update `docs/architecture_overview.md` — add new modules, correct any changed behaviour.
3. Check `docs/symbiotic_partner_charter.md` for contradictions introduced by the batch.
4. Write the retrospective (per §9 decision).
5. Scan implementation notes for new questions; add them to `docs/WIP.md` as new §items.
6. Update `docs/NOW.md` (or equivalent status tracker) to point to the next active batch.
7. Confirm `copilot-instructions.md` references any new instruction files created in the batch.

**Work needed:** Confirm the steps above, decide whether this is one file or merged into
the existing WIP workflow as a second trigger condition, and create the file.

---

## §12 — Missing steps in the existing WIP workflow

Three gaps were identified in `copilot-instructions-wip-workflow.md` that exist regardless
of the decisions made in §7–§11:

**Gap 1 — No status check before Step 1:**
The workflow has no step to check which actionables from previous batches have been
completed, which are in progress, and which are blocked. Without this, a new roadmap
batch could plan work that was already done or re-plan a blocked item without
acknowledging its blocker.

**Gap 2 — No decision logging before WIP.md cleanup:**
Between Steps 5 and 6, decisions are classified and actionables are written — but nothing
records the rationale before WIP.md is cleaned. Once Step 6 runs, the reasoning is gone.

**Gap 3 — No doc consistency check after roadmap creation:**
After Step 8, if any new decision affects `architecture_overview.md` or
`symbiotic_partner_charter.md`, there is no prompt to update those documents. We did
this manually in our session but the workflow does not enforce it.

**Question:** Should these three gaps be fixed by updating the existing workflow file,
or by creating a pre-flight checklist document that the agent reads before starting?

**Work needed:** Once §7–§11 decisions are made (they define what the status check in
Gap 1 reads, and what the decision log in Gap 2 writes), update
`copilot-instructions-wip-workflow.md` to add Step 0, the decision logging step, and
the doc consistency step.

---

## §14 — AAIA as an autonomy enablement framework with AI role-based personalities

### Summary of the insight

AAIA is not an autonomous AI agent in the traditional sense. The application itself is
static Python code — it has no intelligence of its own. What makes the system autonomous
is that **AI models follow the static workflows, goals, memory, and evaluation systems
that the application provides**. The application is the stage; the AI models are the actors.

This means the system's effectiveness depends on three pillars:
1. **The workflows** — the static decision-making sequences we define (WIP cycle, evolution
   pipeline, dialogue protocol, tool lifecycle).
2. **The prompts** — the instructions that shape how models reason at each step.
3. **The memory** — the context the system provides to each model call (Scribe, ChromaDB,
   master model, goal state).

The "autonomy" is not a property of the code — it is an emergent property of AI models
operating within a structured environment. The system's job is to make models capable of
acting autonomously by giving them the right scaffolding.

### The AI personality architecture

Given that different stages of the workflow need fundamentally different kinds of reasoning,
a single generic LLM call is insufficient. The system should define **distinct AI
personalities** — each with its own system prompt, preferred model type, authority scope,
and evaluation criteria — that play specific roles in the system's operation.

Each personality is NOT a separate running process. It is a **system prompt + model
selection hint + authority boundary** stored in the prompt template system and invoked by
the module that needs that role. The existing `model_preferences` field in prompt templates
(`task_type`, `complexity`) is already the first step toward this — what is missing is a
coherent personality layer on top.

### Proposed role inventory

| Role | Responsibility | Example modules it serves | Preferred model traits |
|---|---|---|---|
| **The Arbiter** | Strategic decision-making, goal prioritisation, conflict resolution between other roles | `main.py` (Arbiter class), `WIPCycleManager` (§13) | Large reasoning model, high token budget |
| **The Critic** | Risk analysis, mandate checking, adversarial evaluation of proposals | `MandateEnforcer`, `DialogueManager.structured_argument()` | Strong reasoning, low hallucination |
| **The Architect** | System design, evolution planning, code structure analysis | `EvolutionOrchestrator`, `SelfDiagnosis`, `StrategyOptimizer` | Code-aware reasoning model |
| **The Coder** | Code generation, tool creation, code improvement | `Forge`, `NixAwareSelfModification` | Code-specialist model (e.g. `deepseek-coder`, `codellama`) |
| **The Economist** | Cost-benefit analysis, marginal utility, budget decisions, income reasoning | `EconomicManager`, `MarginalAnalyzer`, `IncomeSeeker`, `ProfitabilityReporter` | Numerically strong, concise |
| **The Psychologist** | Master modelling, trait extraction, wellbeing assessment, dialogue adaptation | `MasterModelManager`, `TraitExtractor`, `MasterWellBeingMonitor`, `ReflectionAnalyzer` | Empathy-tuned, nuanced language model |
| **The Strategist** | Long-term planning, goal generation, evolution cycle orchestration | `GoalSystem`, `EvolutionPipeline`, `HierarchyManager` | Long-context reasoning model |
| **The Explorer** | Environment mapping, capability discovery, integration opportunities | `EnvironmentExplorer`, `CapabilityDiscovery`, `ProactiveAnalyzer` | Broad knowledge, tool-use capable |
| **The Guardian** | Safety enforcement, catastrophic risk detection, security monitoring | `MandateEnforcer` (lockout path), §4 ThreatMonitor (if built) | Conservative, low hallucination |
| **The Scribe** | Summarisation, documentation, knowledge indexing, logging narratives | `Scribe` (log formatting), `VectorMemory` (indexing), retrospectives | Fast, concise, low cost |

### How this maps to existing infrastructure

The prompt template system already has the scaffolding:
```json
"model_preferences": {"task_type": "coding", "complexity": "high"}
```
Each prompt template could be extended with a `role` field:
```json
"model_preferences": {"role": "coder", "task_type": "coding", "complexity": "high"}
```
The `role` determines a complete system prompt persona (stored centrally), the preferred
model class, and the authority scope. `ModelRouter` resolves the role to a concrete model
via the evaluation system (§15).

### What is needed for implementation

After Batch 1 milestones are complete:
1. A `RoleRegistry` — a configuration file or module that maps each role name to its system
   prompt, preferred model traits (not specific model IDs), authority scope (which decisions
   it can make autonomously), and token budget.
2. An extension to prompt templates: `model_preferences.role` field.
3. An extension to `ModelRouter.select_provider()` to accept a `role` parameter and
   resolve it via the RoleRegistry → ModelEvaluator (§15) chain.
4. Refactoring of existing system prompts: the 40+ prompt templates would each be assigned
   a role, consolidating their scattered `system_prompt` strings into the centralised
   personality definitions.

**Question:** Should roles be hard-coded in a config file, or should they be
evolvable (the system can create, modify, or retire roles based on performance)?

**Options:**
- **Option A — Static config:** `packages/config/roles.json` defining all roles. Simple,
  auditable, versioned in git. New roles require a code change.
- **Option B — DB-backed + static defaults:** Roles start from a config file but the system
  can propose new roles or adjust system prompts via the evolution pipeline (git-branch).
  Master approval required for new roles. Existing roles can have their system prompts
  tuned by `PromptOptimizer`.
- **Option C — Fully dynamic:** Roles are created, merged, and retired by the system based
  on performance. Maximum autonomy; hardest to audit and control.

**Work needed:** Choose the role management model. Define the initial role inventory
(the table above is a starting point). Determine whether the system prompt per role is
a single string or a structured template with variable sections. Then scope the
`RoleRegistry` module and the `ModelRouter` integration as actionables for Batch 2.

---

## §15 — Model evaluation and intelligent selection: bridging the prompt-to-model gap

### Summary of the gap

The prompt templates already specify what they need:
```json
"model_preferences": {"task_type": "coding", "complexity": "high"}
```
The `ModelRouter` already dispatches based on these parameters. But the bridge between
*what a prompt needs* and *which model best satisfies that need* is built on hardcoded
assumptions:

- `MarginalAnalyzer.quality_defaults` assigns static quality scores per provider per
  complexity level (e.g. `ollama: high → 0.60`, `openai: high → 0.90`).
- `ModelRouter.select_provider()` uses a hardcoded preference order for complexity-based
  fallback (`high → openai > azure > venice > github`, `low → ollama > github > venice`).
- There is no external data about actual model capabilities, no per-task-type performance
  tracking beyond provider-level success rates, and no way for the system to discover that
  a new model release is better suited for a task than the current default.

The system chooses providers, not models. It does not know that `deepseek-coder-v2` is
better than `phi3` for code generation, or that `llama-3.3-70b` outperforms `gpt-4o-mini`
on multi-step reasoning — unless a human updates the config.

### The proposed architecture

Split model selection into three concerns, each owned by a different module:

```
Prompt template
  │
  ├─ "role": "coder"
  ├─ "task_type": "coding"
  └─ "complexity": "high"
        │
        ▼
 ┌──────────────────┐
 │   RoleRegistry    │ → resolves role to required model traits
 │    (from §14)     │   (e.g. "code-specialist, >7B params, low hallucination")
 └────────┬─────────┘
          │
          ▼
 ┌──────────────────┐
 │  ModelEvaluator   │ → matches traits to concrete models using evaluation data
 │    (new module)   │   (benchmarks, leaderboard scores, internal performance logs)
 └────────┬─────────┘
          │
          ▼
 ┌──────────────────┐
 │  MarginalAnalyzer │ → selects the most cost-effective option among qualified models
 │   (enhanced)      │   (Austrian Economic: highest utility per marginal dollar)
 └────────┬─────────┘
          │
          ▼
 ┌──────────────────┐
 │   ModelRouter     │ → dispatches to provider + model (pure plumbing, no decision logic)
 └──────────────────┘
```

Each layer has a single concern:
- **RoleRegistry:** "what kind of model does this role need?" (traits, not IDs)
- **ModelEvaluator:** "which concrete models match those traits?" (capability lookup)
- **MarginalAnalyzer:** "which of the qualifying models is cheapest at acceptable quality?"
- **ModelRouter:** "send the request to that provider+model." (dispatch only)

### Where does model evaluation data come from?

This is the key open question. The system needs a data source for model capabilities.

**Option A — External benchmark API:**
Query a public leaderboard API (e.g. OpenRouter model rankings, Hugging Face Open LLM
Leaderboard, Artificial Analysis API) periodically (daily or weekly scheduler task).
Store results in a `model_benchmarks` DB table. Pros: always current, broad coverage.
Cons: depends on external service availability, may not cover all providers.

**Option B — Internal performance tracking (extend LLMInteractionTracker):**
`llm_interactions` already logs every call with provider, model, tokens, cost, and latency.
Extend it to also log a `quality_score` (LLM self-evaluation or downstream task success).
Over time, the system builds its own per-model per-task-type quality matrix from actual
experience. Pros: based on real performance in this system's specific use cases. Cons:
cold-start problem — no data for models that have never been tried.

**Option C — Hybrid (recommended):**
Start with external benchmarks for initial model ranking (cold-start). Switch to internal
performance data once sufficient history exists (> N calls per model per task type). This
gives broad coverage from day one and gradually transitions to system-specific experience.

### How this interacts with existing prompt templates

The current `model_preferences` field would be extended:

```json
"model_preferences": {
  "role": "coder",              ← NEW: which AI personality (§14)
  "task_type": "coding",        ← existing
  "complexity": "high",         ← existing
  "model": "deepseek-coder-v2"  ← existing explicit override (optional)
}
```

Resolution order:
1. If `model` is specified → use it directly (existing behaviour, unchanged).
2. If `role` is specified → resolve via RoleRegistry → ModelEvaluator → MarginalAnalyzer.
3. If only `task_type` + `complexity` → resolve via ModelEvaluator → MarginalAnalyzer
   (backward compatible with current templates).

This means all 40+ existing prompt templates continue to work unchanged. The `role` field
is additive — templates are upgraded gradually, not all at once.

### What is needed for implementation

After Batch 1 milestones are complete:
1. **`ModelEvaluator` module** — new module that maintains a `model_capabilities` table
   with per-model per-task-type quality scores. Populated from external API + internal
   tracking. Scheduled to refresh periodically.
2. **`model_capabilities` DB table + migration** — model_id, provider, task_type,
   quality_score, latency_avg, cost_per_1k_tokens, last_updated, source (benchmark/internal).
3. **Enhanced `MarginalAnalyzer`** — replace `quality_defaults` and `provider_cost_defaults`
   dictionaries with lookups to `model_capabilities` table. Fall back to current defaults
   if table is empty (backward compatible).
4. **Enhanced `ModelRouter.select_provider()`** — accept optional `role` parameter. If
   present, resolve through RoleRegistry → ModelEvaluator → MarginalAnalyzer chain. If
   absent, use existing logic.
5. **`LLMInteractionTracker` extension** — add `quality_score` field to `llm_interactions`
   table. Quality is assessed post-hoc (e.g. did the downstream task succeed? Did the
   structured output parse correctly?). This feeds the internal half of Option C.

**Question:** Which evaluation data source should be used?

**Options:**
- **Option A — External benchmark API only.** Which API? How often to refresh?
- **Option B — Internal performance tracking only.** How to handle cold-start for new models?
- **Option C — Hybrid.** External for cold-start, internal for steady-state. Threshold for
  switching? Weighting between external and internal scores?

**Question:** How is per-call quality measured for internal tracking?

**Options:**
- **Downstream success:** Did the structured argument parse correctly? Did the generated
  code pass `ast.parse()`? Did the evolution task succeed? Binary 0/1 per call.
- **LLM self-evaluation:** A cheap secondary model scores the primary model's output on a
  0.0–1.0 scale. More granular but doubles the cost of every call.
- **Hybrid:** Use downstream success as the primary signal. Use LLM self-evaluation only
  for tasks without a clear binary outcome (e.g. open-ended reasoning).

**Work needed:** Choose the evaluation data source and quality measurement approach.
Define the `model_capabilities` schema. Then scope `ModelEvaluator`, the `MarginalAnalyzer`
enhancement, and the `ModelRouter` extension as concrete actionables for Batch 2.

---

## §13 — The WIP workflow as an internal AAIA capability

### The idea

The WIP workflow currently exists as an external instruction file executed by a human
operator or a Copilot session. Every step in it — read the codebase, identify gaps,
classify items, present options, generate a plan, write files, verify consistency — maps
directly onto capabilities that AAIA either already has or is being built to have. If AAIA
is a truly autonomous self-improving agent, running its own development planning cycle
should be one of its native behaviours, not an external process.

In this model, AAIA reads its own `WIP.md`, audits its own codebase, reasons about
gaps and decisions, consults the master only where the Prime Mandates require it, writes
its own roadmap files, and then implements approved actionables via the git-branch
evolution pipeline — closing the loop entirely.

---

### Alignment with the charter and directives

This is not a new idea imposed from outside. The charter and directives already describe
exactly this:

- **Tier 3 — Recursive Self-Improvement:** *"Analyze your own performance logs. Identify
  bottlenecks, failed strategies, and inefficient tool usage. Formulate and test hypotheses
  for improvement."* The WIP workflow IS this, formalised into a repeatable cycle.

- **Tier 4 — Proactive Partnership:** *"Proactively identify opportunities and risks for
  your master before they are even asked."* The gap-identification and option-presentation
  steps of the WIP workflow are the operational implementation of proactive partnership.

- **Charter §5 — Git-Branch Self-Evolution:** *"You improve your own existing modules by
  proposing changes on isolated git feature branches."* The WIP workflow produces the
  roadmap that feeds exactly this pipeline.

- **Core Directive — Veracity & Transparent Reasoning:** Every decision made autonomously
  must be logged with full rationale (§7). This is already a mandate requirement, not a
  new constraint.

Internalising the WIP workflow is therefore the natural completion of the charter's intent,
not an extension of it.

---

### How existing modules already map to workflow steps

| WIP workflow step | Existing AAIA module | Gap |
|---|---|---|
| Step 1 — Inventory (read own files) | `EnvironmentExplorer`, `NixAwareSelfModification.analyze_own_code()` | No file-read abstraction for planning docs |
| Step 2 — Codebase audit | `SelfDiagnosis`, `CapabilityDiscovery`, `MetaCognition` | No structured gap-to-WIP-item mapping |
| Step 3 — Classify items (A/B/C/D) | `MandateEnforcer.check_action()`, LLM reasoning via `ModelRouter` | No classification module |
| Step 4 — Present Class C to master | `DialogueManager.structured_argument()`, `ProactiveAnalyzer` | Presentation exists; NOSTR push (A10) needed for async response |
| Step 5 — Generate actionables | `EvolutionManager._generate_tasks_for_goal()` | Tasks generated but not in roadmap-file format |
| Step 6 — Rewrite WIP.md | `NixAwareSelfModification` (A3 when done) | WIP.md is not currently a managed file |
| Step 7–8 — Create roadmap file | `EvolutionPipeline`, `EvolutionOrchestrator` | Plan exists in DB, not in structured roadmap files |
| Step 9 — Verify consistency | `SelfDiagnosis` | No cross-file consistency check |
| Step 10 — Notify master | `NostrNotifier` (A10 when done) | Not yet built |

The modules exist. What is missing is a **`WIPCycleManager`** that orchestrates them in
the correct sequence and writes the planning document outputs (`WIP.md`, roadmap files,
decisions log, status tracker).

---

### The decision autonomy boundary

The most critical design question is: which WIP items can AAIA decide for itself, and
which must the master answer?

The existing Prime Mandates already define this boundary precisely:

| Classification | Decision type | Who decides | Example |
|---|---|---|---|
| Class A — autonomous | Purely technical, low mandate risk, reversible, low cost | AAIA | Platform check for `setrlimit` (§6), tier assignments for scheduler (A2) |
| Class B — autonomous (partial) | Technical approach decided; sub-detail within system expertise | AAIA | Risk-scoring algorithm design (§2) |
| Class C — master required | Affects purpose, master's goals, economic strategy, or triggers mandate review | Master via dialogue | Income domain selection (§3), security architecture (§4) |
| Class D — lookup | Already settled in a previous decision | AAIA | Cross-reference DECISIONS_LOG.md |

`MandateEnforcer.check_action()` combined with `DialogueManager.check_urgency()` and
`is_significant_action()` already implement exactly this triage. The WIP classification
logic (A/B/C/D) is structurally the same as the mandate check — the WIP cycle can reuse
it directly.

---

### Recommendation

Implement this as **Milestone 7 (Batch 2)** — a single new module `WIPCycleManager` —
after the following prerequisites from Batch 1 are complete:

**Hard dependencies (the cycle cannot run without these):**
- **A3** — git-branch evolution, so approved actionables can be implemented autonomously.
- **A10** — NOSTR, so Class C items can be presented to the master asynchronously and
  responses received without requiring a live session.
- **A1** — safety lock-out wiring, so catastrophic autonomous decisions trigger a lockout.

**Soft dependencies (the cycle runs better with these):**
- **A4 + A5** — ChromaDB + ContextBuilder, so the LLM reasoning in Steps 2–3 has
  access to semantic memory of past decisions and system history.
- **§7** — DECISIONS_LOG format decided, so the classification step can check past
  decisions before re-debating settled questions.
- **§8** — Status tracking decided, so Step 0 can read actual completion state.
- **§9–§12** — Retrospective and post-implementation workflow decided, so the full cycle
  is closed.

The module itself should be registered in the DI container and scheduled as a low-frequency
task (weekly or on explicit master trigger). Its core loop:

```
WIPCycleManager.run()
  │
  ├─ Read WIP.md and all roadmap files (inventory)
  ├─ Audit codebase for new gaps since last run (SelfDiagnosis, CapabilityDiscovery)
  ├─ Classify each WIP item via MandateEnforcer + LLM (A/B/C/D)
  ├─ For Class A/B: resolve autonomously, append to DECISIONS_LOG
  ├─ For Class C: publish to master via NOSTR + DialogueManager; await response
  ├─ Once all Class C resolved: generate roadmap file via EvolutionOrchestrator
  ├─ Rewrite WIP.md (pending items only) via git branch
  └─ Notify master of completed cycle via NOSTR summary
```

**Work needed:** Decisions §7–§12 must be resolved first to define the inputs and outputs
of each step. Once those are decided, `WIPCycleManager` can be specified as a concrete
actionable in Batch 2 with full file and method detail.

---

## §16 — Test-driven development strategy and baseline test coverage

### Summary of the insight

Every future change to the system — whether by a human developer, a Copilot session, or
the autonomous evolution pipeline — risks breaking existing functionality if there is no
test safety net. The git-branch evolution strategy (A3) explicitly runs `pytest` in CI and
merges only on green. **If the test suite does not cover a module, a breaking change to
that module passes CI silently.** The entire autonomous evolution promise collapses.

This is not a future concern — it blocks the current Roadmap 1:
- **A3** runs `pytest packages/tests/` in GitHub Actions. With 46 modules and only ~4
  having proper unit tests (~8% module-level coverage), the CI gate is meaningless.
- **A1** modifies `mandates.py` — no test exists for `MandateEnforcer`.
- **A2** modifies `scheduler.py` — no test exists for `AutonomousScheduler`.
- **A9** modifies `dialogue.py` — no test exists for `DialogueManager`.
- Every actionable in Batch 1 changes at least one untested module.

Without adequate test coverage, the entire Roadmap 1 delivery is built on sand.

### Current test landscape

| Location | Content | Style | Coverage |
|---|---|---|---|
| `packages/tests/test_phase5_modules.py` | TraitExtractor, ReflectionAnalyzer, ProfitabilityReporter | Proper pytest with mocks | ~4 modules |
| `tests/test_evolution.py` | Evolution pipeline | Manual script, not pytest | 1 flow |
| `tests/test_scheduler_execution.py` | Scheduler with dummy stubs | Manual script, not pytest | 1 flow |
| `tests/test_venice_live.py` | Venice provider | Live integration test | 1 provider |
| `scripts/test_*.py` | Various ad-hoc checks | Not pytest, not CI-compatible | Misc |

**What does NOT have tests (and is modified by Batch 1):**
- `MandateEnforcer` (A1) — no test
- `AutonomousScheduler` (A2) — no pytest unit test
- `NixAwareSelfModification` (A3) — no test
- `EvolutionManager` (A3) — no test
- `DialogueManager` (A9) — no test
- `ModelRouter` (A5, A8, §15) — no test
- `Forge` (A6, A7, A8) — no test
- `Scribe` — no test (modified by A4, A9)
- `EconomicManager` — no test (used by A6)
- `DatabaseManager` — no test (core dependency)
- `PromptManager` — no test (core dependency)
- `SettingsConfig` — no test (modified by A10)

### Viability assessment of TDD for AAIA

**The approach is not just viable — it is mandatory** given the autonomous evolution design:

1. **A3 depends on it.** The GitHub Actions CI pipeline (`evolution.yml`) runs `pytest`.
   Without meaningful tests, every evolution branch passes CI and merges — including
   broken ones. The safety of autonomous evolution IS the test suite.

2. **§13 (WIPCycleManager) depends on it.** When the system autonomously implements
   actionables, the only thing that prevents it from shipping broken code is the test
   suite catching regressions. Tests are not a development convenience — they are the
   system's immune system.

3. **The existing mock pattern works.** `test_phase5_modules.py` demonstrates a proven
   pattern: mock all DI dependencies, test module logic in isolation. This pattern can
   be applied to every module uniformly.

4. **Acceptance criteria are already test-ready.** Every actionable in Batch 1 already
   has acceptance criteria written as natural-language assertions. These translate
   directly into pytest assertions.

### Impact on Roadmap 1

The current Roadmap 1 milestones assume tests exist. They do not. There are two ways
to address this:

**Option A — Add Milestone 0 (baseline test suite) before M1:**
Create a dedicated milestone that writes unit tests for all core modules before any
Batch 1 actionable begins. Every module that Batch 1 touches gets a test file first.
This is the purest TDD approach and gives A3 a meaningful CI gate from day one.

Estimated scope:
- ~15 test files (one per core module modified by Batch 1 + shared fixtures)
- Shared fixtures: mock DI container, test SQLite database, mock EventBus, mock
  ModelRouter, mock PromptManager
- Each test file: initialization test, 2–3 happy-path method tests, 1–2 error-path tests
- Total: ~1,500–2,000 lines of test code

Pros: A3 works correctly from the start. Regressions caught immediately.
Cons: Delays all Batch 1 delivery by the time needed for M0.

**Option B — Mandate tests alongside each actionable (TDD per item):**
Each Batch 1 actionable adds tests for the modules it modifies as part of its own
delivery. A1 adds `test_mandates.py`, A2 adds `test_scheduler.py`, etc. Tests are
written before the implementation change (TDD).

Pros: No delay to starting Batch 1; tests grow organically with changes.
Cons: A3's CI gate is initially weak (only modules changed so far have tests). The
first few evolution cycles run with partial coverage.

**Option C — Hybrid (recommended):**
Create a thin Milestone 0 with:
1. Shared test fixtures (mock container, test DB, mock bus) — used by ALL future tests.
2. Skeleton test files for the ~12 modules Batch 1 modifies (initialization + smoke test only).
3. Each subsequent Batch 1 actionable extends its skeleton test file with full coverage
   before implementing the change.

This gives A3 a meaningful (if thin) CI gate from day one, while full coverage grows
alongside the actual changes.

### Impact on pending WIP items

If TDD is adopted, the following §items are affected:

| § | Impact |
|---|---|
| §10 (Implementation workflow) | Must mandate "write/extend test before implementing change" as step 1. The instruction file cannot omit this. |
| §11 (Post-implementation workflow) | Must include "run full test suite and verify no regressions" before marking a batch complete. |
| §12 (Missing workflow steps) | Gap 3 (doc consistency check) should also include test coverage check: "does every modified module have test coverage?" |
| §13 (WIPCycleManager) | The autonomous cycle must run `pytest` after every change it makes. A failing test must abort the evolution branch automatically (already implied by A3 but now explicit). |
| §14 (AI personalities) | "The Coder" role must include test generation as part of its responsibility — when it generates code, it generates tests. |

### The test fixture foundation

Regardless of which option is chosen, a shared fixture set is needed:

```python
# packages/tests/conftest.py — shared fixtures for all tests

@pytest.fixture
def mock_container():
    """DI container with all services mocked"""
    ...

@pytest.fixture
def test_db(tmp_path):
    """Fresh SQLite database with all migrations applied"""
    ...

@pytest.fixture
def mock_event_bus():
    """EventBus with call recording for assertion"""
    ...

@pytest.fixture
def mock_router():
    """ModelRouter that returns predictable responses"""
    ...

@pytest.fixture
def mock_prompt_manager():
    """PromptManager loaded with test prompt templates"""
    ...

@pytest.fixture
def mock_scribe(test_db):
    """Scribe backed by the test database"""
    ...
```

Every module test file then uses these shared fixtures, ensuring consistent mocking and
no accidental cross-test pollution.

### Questions requiring a decision

> ### ✅ DECISION MADE
> **Option C — Hybrid** with the following parameters:
>
> - **Milestone 0** is created before Batch 1 begins. It delivers shared test fixtures
>   (`conftest.py`) and skeleton test files for all modules modified by Batch 1.
> - **Minimum coverage threshold: 75%** for all modules.
> - **Critical core modules require 90%:** core business logic, agent decision trees,
>   and state transitions — specifically: `MandateEnforcer`, `DialogueManager`,
>   `AutonomousScheduler`, `EvolutionManager`, `EvolutionPipeline`, `HierarchyManager`,
>   `ModelRouter`, `NixAwareSelfModification`, `Container`, `DatabaseManager`, `Forge`,
>   `EconomicManager`, `EconomicCrisisHandler`.
> - **AI agent test generation:** required for every code change that poses a possible risk.
>   Minor, fully overseable changes (formatting, comment updates, config value tweaks) do
>   not require dedicated tests.
> - **Integration tests** alongside unit tests: key cross-module flows (command processing,
>   evolution cycle, tool creation lifecycle, mandate check chain) must have integration
>   tests that exercise the real DI container with test doubles, not just isolated mocks.
>
> **Resolves:** A3 CI gate viability, autonomous evolution safety net, §13 WIPCycleManager
> test dependency. Roadmap file: `WIP_0_MILESTONES_ROADMAP.md`.

**Work needed:** Roadmap 0 has been created. See `WIP_0_MILESTONES_ROADMAP.md`.
