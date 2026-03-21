# AAIA Copilot Instructions

**Main instruction file - See topic-specific files for detailed guidance**

## Quick Reference

For detailed instructions on specific topics, Copilot can reference:
- **Architecture**: `.github/copilot-instructions-architecture.md` - DI Container, PromptManager, Event Bus
- **Testing**: `.github/copilot-instructions-testing.md` - WSL, CLI, batch mode testing
- **Build & Scripts**: `.github/copilot-instructions-build.md` - Python compilation, bash script standards
- **Patterns**: `.github/copilot-instructions-patterns.md` - Code templates, common patterns
- **WIP Workflow**: `.github/copilot-instructions-wip-workflow.md` - Phase A: WIP.md → decisions → rationale → roadmap → implementation plan; Phase B: TDD implementation → verification → status update

## Essential Constraints (Always Apply)

- ❌ **NO direct instantiation** - use DI Container
- ❌ **NO hardcoded prompts** - use PromptManager
- ✅ **Always register** new modules in `modules/setup.py`
- ✅ **Bash scripts: LF line endings only** (not CRLF)
- ✅ **Python build: use `py_compile`** for verification
- ⚠️ **PowerShell: never use multi-line `python -c`** — write to a temp `.py` file instead (hangs terminal). Also, avoid complex PowerShell string operations with special characters — use a temp Python script instead.
- ⚠️ **Per-implementation phase: create ONLY ONE final markdown summary file**

## Project Context

- **Language**: Python (no traditional build needed)
- **Environment**: WSL + Nix (required for testing)
- **Architecture**: DI Container + Event Bus + PromptManager
- **Path**: `/mnt/c/Users/Marcelo.Trenkenchu/source/repos/matren6/aaia`

## Project Planning Structure

- **BATCHes** contain **MILESTONEs**. Batches are numbered incrementally (1, 2, ...). Milestones are numbered globally across all batches (not per-batch).
- Each batch has one **RATIONALE** file and one **ROADMAP** file.
- Each milestone gets its own **IMPLEMENTATION PLAN** file.
- **File naming conventions**:
  - Rationale: `WIP_N_RATIONALE.md`
  - Roadmap: `WIP_N_MILESTONES_ROADMAP.md`
  - Implementation Plan: `PLAN_MILESTONE_M_IMPLEMENTATION.md` where N is the batch number and M is the global milestone number.

## When to Reference Specific Instructions

- **Adding new module?** → See `copilot-instructions-architecture.md`
- **Running tests?** → See `copilot-instructions-testing.md`
- **Creating bash script?** → See `copilot-instructions-build.md`
- **Need code template?** → See `copilot-instructions-patterns.md`
- **Processing WIP.md items into a roadmap?** → See `copilot-instructions-wip-workflow.md`

