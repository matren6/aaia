# Implementation Plan — Milestone 7: Evolution Pipeline
> Step-by-step TDD instructions for implementing `WIP_1_MILESTONES_ROADMAP.md` Milestone 7 (A3).
> Written for a developer or AI agent to follow without ambiguity.
> **Complete every step in order. Do not skip steps.**

---

## Implementation Status

> **Milestone 7 is not started.**
> Full status tracked in [`docs/WIP_1_MILESTONES_ROADMAP.md`](WIP_1_MILESTONES_ROADMAP.md).
> Decision rationale: [`docs/WIP_1_RATIONALE.md`](WIP_1_RATIONALE.md).

---

## Before You Start

### Prerequisites

- Milestone 6 is complete — 183 tests passing, Batch 0 production bugs fixed.
- `test.yml` already triggers on push to `evolution/*` branches and runs pytest.
- `NixAwareSelfModification.modify_module()` is a stub (plans but never writes code).

### Rules

1. **TDD: write tests first.** Every code change starts with a failing test.
2. **Never make a real LLM call in a test.** Always use `Mock()`.
3. **Never connect to a real database in a test.** Always use `test_db` from `conftest.py`.
4. **Never make real git calls in a unit test.** Mock `subprocess.run` for git operations.
5. **One test function = one behaviour.**
6. **Always verify after each step** using the exact VERIFY command shown.
7. **If a VERIFY step fails,** fix the error before moving to the next step.

---

## Step 1 — Add `apply_improvement()` to NixAwareSelfModification

### Step 1.1 — TDD Red Phase: Write tests for git-branch evolution

**ACTION:** Add the following tests to `packages/tests/test_nix_self_modification.py`:

```python
from unittest.mock import patch, call, Mock
import json

def test_apply_improvement_creates_branch(self, nix, tmp_path):
    """apply_improvement() creates an evolution/* git branch."""
    module_file = tmp_path / "test_module.py"
    module_file.write_text("# original")
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
        result = nix.apply_improvement(
            module_path=str(module_file),
            improved_code="# improved",
            description="test improvement"
        )
    # Verify git checkout -b evolution/* was called
    branch_call = mock_run.call_args_list[0]
    assert 'checkout' in str(branch_call) and '-b' in str(branch_call)
    assert 'evolution/' in str(branch_call)

def test_apply_improvement_writes_code(self, nix, tmp_path):
    """apply_improvement() writes the improved code to the module file."""
    module_file = tmp_path / "test_module.py"
    module_file.write_text("# original")
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
        nix.apply_improvement(
            module_path=str(module_file),
            improved_code="# improved code",
            description="test"
        )
    assert module_file.read_text() == "# improved code"

def test_apply_improvement_runs_py_compile(self, nix, tmp_path):
    """apply_improvement() validates the new code with py_compile."""
    module_file = tmp_path / "test_module.py"
    module_file.write_text("# original")
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
        with patch('py_compile.compile') as mock_compile:
            nix.apply_improvement(
                module_path=str(module_file),
                improved_code="# valid python",
                description="test"
            )
            mock_compile.assert_called_once()

def test_apply_improvement_pushes_branch(self, nix, tmp_path):
    """apply_improvement() runs git add, commit, push on success."""
    module_file = tmp_path / "test_module.py"
    module_file.write_text("# original")
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
        result = nix.apply_improvement(
            module_path=str(module_file),
            improved_code="# improved",
            description="improve X"
        )
    git_commands = [str(c) for c in mock_run.call_args_list]
    assert any('commit' in c for c in git_commands)
    assert any('push' in c for c in git_commands)
    assert result['success'] is True
    assert 'evolution/' in result['branch']

def test_apply_improvement_rollback_on_compile_failure(self, nix, tmp_path):
    """apply_improvement() rolls back the branch on py_compile failure."""
    module_file = tmp_path / "test_module.py"
    module_file.write_text("# original")
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
        with patch('py_compile.compile', side_effect=py_compile.PyCompileError('f','e','f')):
            result = nix.apply_improvement(
                module_path=str(module_file),
                improved_code="def bad(:\n    pass",
                description="broken"
            )
    assert result['success'] is False
    # Verify rollback: git checkout main was called
    git_commands = [str(c) for c in mock_run.call_args_list]
    assert any('checkout' in c and 'main' in c for c in git_commands)

def test_apply_improvement_rollback_on_push_failure(self, nix, tmp_path):
    """apply_improvement() rolls back on git push failure."""
    module_file = tmp_path / "test_module.py"
    module_file.write_text("# original")
    call_count = [0]
    def side_effect(*args, **kwargs):
        call_count[0] += 1
        cmd = args[0] if args else kwargs.get('args', [])
        if 'push' in str(cmd):
            return Mock(returncode=1, stdout='', stderr='push failed')
        return Mock(returncode=0, stdout='', stderr='')
    with patch('subprocess.run', side_effect=side_effect):
        result = nix.apply_improvement(
            module_path=str(module_file),
            improved_code="# good code",
            description="test"
        )
    assert result['success'] is False
    assert 'rollback' in result.get('outcome', '').lower() or 'fail' in result.get('outcome', '').lower()

def test_apply_improvement_logs_to_scribe(self, nix, mock_scribe, tmp_path):
    """apply_improvement() logs the outcome via Scribe."""
    module_file = tmp_path / "test_module.py"
    module_file.write_text("# original")
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
        nix.apply_improvement(
            module_path=str(module_file),
            improved_code="# improved",
            description="test"
        )
    mock_scribe.log_action.assert_called()
```

Also add `import py_compile` at the top of the test file.

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_nix_self_modification.py -v -k "apply_improvement"; cd ..
```
Expected: all new tests FAIL (method does not exist yet).

---

### Step 1.2 — TDD Green Phase: Implement `apply_improvement()`

**ACTION:** In `packages/modules/nix_aware_self_modification.py`, add the `apply_improvement()`
method after `modify_module()`. This is the core git-branch evolution pipeline:

```python
import py_compile

def apply_improvement(self, module_path: str, improved_code: str,
                      description: str) -> Dict[str, Any]:
    """
    Apply a code improvement via the git-branch evolution pipeline.

    1. Create evolution/<timestamp>-<module> branch
    2. Write improved code to the module file
    3. Validate with py_compile
    4. git add, commit, push
    5. On failure: rollback (checkout main, delete branch)

    Returns dict with keys: success, branch, outcome
    """
    module_name = Path(module_path).stem
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    branch_name = f"evolution/{timestamp}-{module_name}"
    original_code = Path(module_path).read_text() if Path(module_path).exists() else ""

    try:
        # Step 1: Create feature branch
        self._git("checkout", "-b", branch_name)

        # Step 2: Write improved code
        Path(module_path).write_text(improved_code)

        # Step 3: Validate with py_compile
        try:
            py_compile.compile(module_path, doraise=True)
        except py_compile.PyCompileError as e:
            # Restore original code and rollback
            Path(module_path).write_text(original_code)
            self._git_rollback(branch_name)
            self.scribe.log_action(
                f"Evolution rollback: {module_name}",
                f"py_compile failed: {e}",
                "rollback"
            )
            return {'success': False, 'branch': branch_name,
                    'outcome': f'Rollback: compile error — {e}'}

        # Step 4: git add, commit, push
        self._git("add", module_path)
        self._git("commit", "-m", f"evolution: {description}")
        push_result = self._git("push", "origin", branch_name, check=False)

        if push_result.returncode != 0:
            Path(module_path).write_text(original_code)
            self._git_rollback(branch_name)
            self.scribe.log_action(
                f"Evolution rollback: {module_name}",
                f"git push failed: {push_result.stderr}",
                "rollback"
            )
            return {'success': False, 'branch': branch_name,
                    'outcome': f'Rollback: push failed — {push_result.stderr}'}

        # Step 5: Success — log and return
        self.scribe.log_action(
            f"Evolution pushed: {module_name}",
            f"Branch {branch_name}: {description}",
            "evolution_pushed"
        )
        return {'success': True, 'branch': branch_name,
                'outcome': f'Pushed branch {branch_name}'}

    except Exception as e:
        # Catch-all rollback
        try:
            Path(module_path).write_text(original_code)
            self._git_rollback(branch_name)
        except Exception:
            pass
        self.scribe.log_action(
            f"Evolution failed: {module_name}", str(e), "error"
        )
        return {'success': False, 'branch': branch_name,
                'outcome': f'Error: {e}'}

def _git(self, *args, check=True) -> subprocess.CompletedProcess:
    """Run a git command from the project root."""
    cmd = ["git"] + list(args)
    return subprocess.run(
        cmd, cwd=str(self.project_root),
        capture_output=True, text=True,
        check=False  # We handle errors ourselves
    )

def _git_rollback(self, branch_name: str):
    """Rollback: checkout main and delete the evolution branch."""
    self._git("checkout", "main")
    self._git("branch", "-D", branch_name)
```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_nix_self_modification.py -v; cd ..
```
All tests must pass.

---

## Step 2 — Wire `apply_improvement()` into EvolutionManager

### Step 2.1 — TDD Red Phase: Test that optimization calls apply_improvement

**ACTION:** Add a test to `packages/tests/test_evolution.py`:

```python
def test_execute_optimization_calls_apply_improvement(self, evolution):
    """When analyze_own_code finds improvements, apply_improvement is called."""
    evolution.diagnosis.analyze_own_code.return_value = {
        'complexities': [{'function': 'f', 'complexity': 10}],
        'improvements': [{'module': 'router', 'code': '# better', 'description': 'simplify'}]
    }
    evolution.modification.apply_improvement.return_value = {
        'success': True, 'branch': 'evolution/test', 'outcome': 'pushed'
    }
    result = evolution._execute_optimization_task({'task': 'optimize router'})
    evolution.modification.apply_improvement.assert_called_once()
```

**VERIFY (Red):**
```powershell
cd packages; python -m pytest tests/test_evolution.py -v -k "apply_improvement"; cd ..
```
Expected: FAIL (apply_improvement is never called in current code).

---

### Step 2.2 — TDD Green Phase: Update `_execute_optimization_task()`

**ACTION:** In `packages/modules/evolution.py`, update `_execute_optimization_task()` to
call `self.modification.apply_improvement()` when improvements are found:

Replace the current return-only block:
```python
return f"Analyzed {module}: Found {len(analysis['complexities'])} complex functions..."
```

With:
```python
if improvements:
    imp = improvements[0]
    result = self.modification.apply_improvement(
        module_path=f"packages/modules/{module}.py",
        improved_code=imp.get('code', ''),
        description=imp.get('description', f'Optimize {module}')
    )
    if result.get('success'):
        return f"Evolution pushed for {module}: {result.get('branch')}"
    else:
        return f"Evolution failed for {module}: {result.get('outcome')}"
return f"Analyzed {module}: Found {len(analysis['complexities'])} complex functions. Suggestions: {len(improvements)}"
```

**VERIFY (Green):**
```powershell
cd packages; python -m pytest tests/test_evolution.py -v; cd ..
```
All evolution tests must pass.

---

## Step 3 — Create the Evolution CI Workflow

### Step 3.1 — Create `.github/workflows/evolution.yml`

**ACTION:** Create a GitHub Actions workflow that triggers on `evolution/*` branches,
runs the test suite, and on pass: merges to main and deletes the branch.

The existing `test.yml` already runs tests on `evolution/*` pushes. The new workflow
adds the auto-merge step on test success.

```yaml
name: Evolution Auto-Merge

on:
  push:
    branches:
      - "evolution/*"

permissions:
  contents: write

jobs:
  validate-and-merge:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v4
        with:
          fetch-depth: 0  # Full history for merge

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install pytest pytest-cov
          pip install -r packages/requirements.txt

      - name: Compile check (py_compile)
        run: |
          python -m py_compile packages/modules/*.py

      - name: Run full test suite
        run: |
          cd packages
          python -m pytest tests/ -q --tb=short

      - name: Merge to main on success
        if: success()
        run: |
          git config user.name "AAIA Evolution"
          git config user.email "aaia@localhost"
          BRANCH_NAME="${GITHUB_REF#refs/heads/}"
          MERGE_SHA=$(git rev-parse HEAD)
          git checkout main
          git merge --no-ff "$BRANCH_NAME" -m "evolution: merge $BRANCH_NAME"
          git push origin main
          git push origin --delete "$BRANCH_NAME"
          echo "Merged $BRANCH_NAME (SHA: $MERGE_SHA) into main"

      - name: Delete branch on failure
        if: failure()
        run: |
          BRANCH_NAME="${GITHUB_REF#refs/heads/}"
          git push origin --delete "$BRANCH_NAME" || true
          echo "Deleted failed evolution branch: $BRANCH_NAME"
```

**VERIFY:**
```powershell
python -c "import yaml; yaml.safe_load(open('.github/workflows/evolution.yml'))" 2>&1
```
If `yaml` is not installed: verify the file is valid YAML by visual inspection.

---

### Step 3.2 — Create `.github/dependabot.yml`

**ACTION:** Create Dependabot configuration for Python dependencies:

```yaml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/packages"
    schedule:
      interval: "weekly"
```

**VERIFY:** File exists and is valid YAML.

---

## Step 4 — Integration Test

### Step 4.1 — Add integration test for the evolution pipeline

**ACTION:** Create `packages/tests/integration/test_evolution_pipeline.py` (or extend existing):

```python
def test_evolution_pipeline_end_to_end(mock_scribe, mock_router, mock_prompt_manager, tmp_path):
    """Full pipeline: analysis → apply_improvement → branch created → push attempted."""
    from modules.nix_aware_self_modification import NixAwareSelfModification
    from unittest.mock import patch, Mock

    nix = NixAwareSelfModification(
        scribe=mock_scribe, router=mock_router, forge=Mock(), prompt_manager=mock_prompt_manager
    )

    module_file = tmp_path / "target_module.py"
    module_file.write_text("def old():\n    pass\n")

    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
        result = nix.apply_improvement(
            module_path=str(module_file),
            improved_code="def new():\n    return True\n",
            description="refactor old to new"
        )

    assert result['success'] is True
    assert 'evolution/' in result['branch']
    # Verify: branch created, code written, committed, pushed
    git_cmds = [str(c) for c in mock_run.call_args_list]
    assert any('checkout' in c and '-b' in c for c in git_cmds)
    assert any('commit' in c for c in git_cmds)
    assert any('push' in c for c in git_cmds)
    # Verify module file has new code
    assert module_file.read_text() == "def new():\n    return True\n"
```

**VERIFY:**
```powershell
cd packages; python -m pytest tests/integration/test_evolution_pipeline.py -v; cd ..
```

---

## Step 5 — Full Suite Verification

**VERIFY:**
```powershell
cd packages; python -m pytest tests/ -q --tb=line; cd ..
```
Expected: 183+ passed (new tests from Steps 1–4), 0 failed.

---

## Milestone 7 Completion Checklist

- [ ] `apply_improvement()` creates an `evolution/*` branch
- [ ] `apply_improvement()` writes improved code, validates with `py_compile`
- [ ] `apply_improvement()` runs `git add`, `commit`, `push`
- [ ] On local compile failure: branch is rolled back, original code restored
- [ ] On push failure: branch is rolled back, `action_log` records the rollback
- [ ] On success: `action_log` records the branch name
- [ ] `_execute_optimization_task()` calls `apply_improvement()` when improvements exist
- [ ] `.github/workflows/evolution.yml` exists: compile check → pytest → merge or delete
- [ ] `.github/dependabot.yml` exists: weekly pip updates
- [ ] All existing tests pass (zero regressions)
- [ ] Integration test verifies end-to-end pipeline with mocked git
