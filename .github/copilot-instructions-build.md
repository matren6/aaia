# AAIA Build & Script Standards

## Python Compilation (No Traditional Build Needed)

Python projects don't have traditional builds like C#, Java, or C++. When asked to "build", use **verification only**:

### Verification Commands:

```bash
# Verify individual files compile without syntax errors
python3 -m py_compile packages/modules/scribe.py
python3 -m py_compile packages/modules/database_manager.py

# Verify entire directory
find packages -name "*.py" -exec python3 -m py_compile {} +

# Quick check specific module
python3 -m py_compile packages/modules/*.py
```

### What This Does:
- Checks Python syntax
- Compiles to bytecode (.pyc)
- Reports syntax errors
- Does NOT create executable

### When to Use:
- After modifying Python files
- Before committing changes
- When asked to "build solution"
- To verify code is valid

---

## Bash Script Requirements (CRITICAL)

### Line Endings MUST Be LF Only

**ALL bash scripts MUST use LF line endings ONLY** (Unix standard).

**CRLF (Windows line endings) breaks bash in Linux/WSL with "bad interpreter" error**.

### Rules When Creating Bash Scripts:

1. **Set line endings to LF** (not CRLF) in your editor
2. **Verify with**: `file scripts/script.sh` 
   - ✅ Good: `shell script, ASCII text`
   - ❌ Bad: `shell script, ASCII text, with CRLF line terminators`
3. **Fix if broken**: `sed -i 's/\r$//' scripts/script.sh`
4. **Make executable**: `chmod +x scripts/script.sh`

### Example Script Template:

```bash
#!/bin/bash
# Script description
# Must use LF line endings (not CRLF)

set -e  # Exit on error

cd "$(dirname "$0")/.."  # Navigate to project root

echo "Script running..."
# Your code here
```

### How to Fix Broken Scripts:

If you see error: `/bin/bash^M: bad interpreter: No such file or directory`

**Fix with**:
```bash
# Convert CRLF to LF
sed -i 's/\r$//' scripts/script.sh

# Or using dos2unix (if available)
dos2unix scripts/script.sh
```

### Scripts in This Project:

All scripts must have LF line endings:
- `scripts/dry_run_test.sh` - ✅ LF verified
- `scripts/monitor_dry_run.sh` - ✅ LF verified
- `scripts/wsl_test.sh` - ✅ LF verified
- `scripts/verify_database.py` - Python (LF)
- Any new `scripts/*.sh` - **MUST be LF**

---

## Quick Reference

### Creating New Bash Script:
```bash
# 1. Create file
cat > scripts/my_script.sh << 'EOF'
#!/bin/bash
echo "Hello"
EOF

# 2. Fix line endings
sed -i 's/\r$//' scripts/my_script.sh

# 3. Make executable
chmod +x scripts/my_script.sh

# 4. Verify
file scripts/my_script.sh
# Should show: "shell script, ASCII text" (no CRLF warning)
```

### Verifying Python Files:
```bash
# Check if file compiles
python3 -m py_compile packages/modules/my_module.py

# Check all modified files
git diff --name-only | grep "\.py$" | xargs python3 -m py_compile
```

---

## Key Constraints

- ✅ **Bash scripts: LF line endings only** (not CRLF)
- ✅ **Python build: use `py_compile`** for verification
- ✅ **Always verify** scripts work in WSL
- ✅ **Fix line endings** before committing
- ⚠️ Make sure to only use LF as line ending to avoid issues in WSL and Nix environments

---

## PowerShell Terminal Rules (CRITICAL)

### ❌ Never use multi-line `python -c` in PowerShell

PowerShell treats an **unclosed quote or open parenthesis** as an incomplete expression
and enters a `>>` continuation prompt — hanging indefinitely, waiting for more input.
This happens with any `python -c "..."` block that spans multiple lines.

**Broken pattern — DO NOT USE:**
```powershell
# This hangs — PowerShell waits for closing input:
python -c "
import ast
for x in items:
    print(x)
"
```

### ✅ Use a temporary script file instead

When Python code needs more than one line, write it to a `.py` file first, then run it:

```powershell
# Step 1: write the script
@'
import ast, os
for f in os.listdir("packages/modules"):
    print(f)
'@ | Set-Content "$env:TEMP\aaia_check.py"

# Step 2: run it
python "$env:TEMP\aaia_check.py"

# Step 3: clean up
Remove-Item "$env:TEMP\aaia_check.py"
```

### ✅ For simple single-line checks, keep it genuinely single-line

```powershell
# Fine — single unbroken line:
python -c "import ast; print('ok')"

# Fine — PowerShell array pipeline:
Get-ChildItem "packages/modules" -Filter "*.py" | Select-Object -ExpandProperty Name
```

### ✅ Use `Select-String` for grep-style searches instead of Python

```powershell
# Find all except-pass patterns across modules:
Select-String -Path "packages\modules\*.py" -Pattern "^\s*pass$" -Context 1,0
```

### Rules summary

| Scenario | Approach |
|---|---|
| Multi-line Python analysis | Write to `$env:TEMP\script.py`, run, delete |
| Single-line Python check | `python -c "one; liner; only"` |
| File content search | `Select-String` with `-Pattern` |
| Directory listing / file ops | Native PowerShell cmdlets (`Get-ChildItem`, `Move-Item`, etc.) |
| Any command that might block | Add a comment noting the hang risk; prefer file-based approach |
| Chaining commands | Use `;` not `&&` — PowerShell does not support `&&` as a statement separator |

### If a command hangs

Press **Ctrl+C** to cancel. Then rewrite using the temp-file pattern above.
