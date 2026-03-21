"""
Find all single-statement except handlers that silently swallow errors.
Reports: pass, bare return, return of empty literal, continue.
"""
import ast
import os

MODULES_DIR = os.path.join(os.path.dirname(__file__), "..", "packages", "modules")

EMPTY_RETURN_TYPES = (ast.Constant, ast.List, ast.Dict, ast.Tuple, ast.Set)

results = []

for fname in sorted(os.listdir(MODULES_DIR)):
    if not fname.endswith(".py") or fname.startswith("__"):
        continue
    fpath = os.path.join(MODULES_DIR, fname)
    try:
        src = open(fpath, encoding="utf-8").read()
        tree = ast.parse(src)
    except Exception as ex:
        print(f"SKIP {fname}: {ex}")
        continue

    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if len(node.body) != 1:
            continue
        stmt = node.body[0]
        if isinstance(stmt, ast.Pass):
            results.append((fname, node.lineno, "pass"))
        elif isinstance(stmt, ast.Continue):
            results.append((fname, node.lineno, "continue"))
        elif isinstance(stmt, ast.Return):
            val = stmt.value
            if val is None or isinstance(val, EMPTY_RETURN_TYPES):
                label = "return None" if val is None else f"return {type(val).__name__}"
                results.append((fname, node.lineno, label))

if results:
    print(f"\nFound {len(results)} silent exception handler(s):\n")
    for fname, lineno, kind in results:
        print(f"  {fname}:{lineno:<6} -> {kind}")
else:
    print("No silent exception handlers found.")
