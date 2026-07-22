"""LotWatch static and source-quality checks.

Run from the LotWatch directory:

    python -B tests/test_static.py

The path resolver also supports a standalone public checkout with this file at
tests/test_static.py and the runtime source at the repository root.
"""

import ast
import re
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
WORKSPACE_PROJECT = HERE.parent / "project"
PROJECT = WORKSPACE_PROJECT if WORKSPACE_PROJECT.is_dir() else HERE.parent
GAME = WORKSPACE_PROJECT.parent if WORKSPACE_PROJECT.is_dir() else PROJECT

PYTHON_FILES = [
    "theme.py", "geometry.py", "lot.py", "gate.py", "vehicles.py",
    "dashboard.py", "main.py",
]


def read_project(name):
    return (PROJECT / name).read_text(encoding="utf-8")


source = {name: read_project(name) for name in PYTHON_FILES}
all_source = "\n".join(source.values())
results = []


def check(name, condition, detail=""):
    ok = bool(condition)
    results.append((name, ok, detail))
    line = ("PASS" if ok else "FAIL") + " | " + name
    if not ok and detail:
        line += "   >> " + str(detail)
    print(line, flush=True)


def project_ast(name):
    return ast.parse(source[name], filename=str(PROJECT / name))


# Parse and compile every shipped Python module without writing bytecode.
for filename in PYTHON_FILES:
    try:
        tree = project_ast(filename)
        compile(tree, str(PROJECT / filename), "exec")
        parsed = True
    except (SyntaxError, ValueError) as exc:
        parsed = False
        check(filename + " parses and compiles", False, exc)
    if parsed:
        check(filename + " parses and compiles", True)


# Runtime assets are limited to Panda3D's bundled cube model.
banned_asset_tokens = [
    "loadTexture", "loadSfx", "loadMusic", "loadFont", ".egg", ".bam",
    ".png", ".jpg", ".jpeg", ".wav", ".ogg", ".ttf",
]
asset_hits = [token for token in banned_asset_tokens if token in all_source]
check("no external asset references", not asset_hits, asset_hits)

model_calls = re.findall(r"loadModel\(([^)]*)\)", all_source)
non_builtin_calls = [call for call in model_calls if '"models/box"' not in call]
check("only Panda3D's bundled models/box is loaded", not non_builtin_calls,
      non_builtin_calls)
check("built-in cube textures are disabled for solid colors",
      "setTextureOff(1)" in source["geometry.py"])


# Scan authored text with actual Unicode code points and byte-level BOM checks.
forbidden_codepoints = {
    0x2014,  # em dash
    0x200B,  # zero-width space
    0x00A0,  # non-breaking space
    0x00AD,  # soft hyphen
    0x200D,  # zero-width joiner
    0xFEFF,  # byte-order mark character
}
text_roots = [PROJECT]
if WORKSPACE_PROJECT.is_dir():
    text_roots.extend([HERE, GAME])

text_files = set()
for root in text_roots:
    for path in root.rglob("*"):
        if (path.is_file() and "provided" not in path.parts
                and "__pycache__" not in path.parts
                and path.suffix.lower() in {".py", ".md", ".txt", ".prc", ".json"}):
            text_files.add(path)
for name in [".gitignore"]:
    candidate = PROJECT / name
    if candidate.is_file():
        text_files.add(candidate)

text_issues = []
for path in sorted(text_files):
    data = path.read_bytes()
    if data.startswith(bytes((0xEF, 0xBB, 0xBF))):
        text_issues.append((str(path), "UTF-8 BOM"))
    text = data.decode("utf-8")
    bad = sorted({"U+%04X" % ord(char) for char in text
                  if ord(char) in forbidden_codepoints})
    if bad:
        text_issues.append((str(path), bad))
check("authored text is UTF-8 without BOM or forbidden characters",
      not text_issues, text_issues)


# Required architecture and excluded-system checks.
for constant in [
        "COLS", "ROWS", "TOTAL", "SPACE_W", "SPACE_L", "GAP", "PITCH",
        "SPAWN_INTERVAL", "DWELL_MIN", "DWELL_MAX", "GATE_OPEN_ANGLE",
        "DRIVE_SPEED", "SIM_STEP"]:
    check("theme defines " + constant,
          re.search(r"^\s*%s\s*=" % constant, source["theme.py"], re.M) is not None)

check("reservation subsystem is absent",
      "RESERVED" not in all_source and "reserve_free" not in all_source)
check("parking space exposes only FREE and OCCUPIED states",
      "FREE = 0" in source["lot.py"] and "OCCUPIED = 1" in source["lot.py"])
check("vehicle assignments begin during entry",
      "v.assigned_index = self.rng.choice(free)" in source["vehicles.py"])

main_tree = project_ast("main.py")
task_adds = [node for node in ast.walk(main_tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == "add"]
check("main registers exactly one task", len(task_adds) == 1, len(task_adds))

entry_guards = []
for node in main_tree.body:
    if isinstance(node, ast.If):
        entry_guards.append(ast.unparse(node.test))
check("main has an exact protected entry point",
      "__name__ == '__main__'" in entry_guards, entry_guards)
check("elapsed time is preserved in a fixed-step accumulator",
      "self._time_accumulator += dt" in source["main.py"]
      and "theme.SIM_STEP" in source["main.py"]
      and "self._time_accumulator = 0.0" in source["main.py"]
      and "DT_CLAMP" not in source["main.py"])
check("vehicle motion is delta-time based", "* dt" in source["vehicles.py"])
check("gate motion is delta-time based", "* dt" in source["gate.py"])

check("R is bound to reset",
      re.search(r"accept\(\s*[\"']r[\"']\s*,\s*self\.reset", source["main.py"])
      is not None)
check("Escape is bound to clean exit",
      re.search(r"accept\(\s*[\"']escape[\"']\s*,\s*self\.userExit",
                source["main.py"]) is not None)
check("dashboard uses resize-safe anchors",
      "a2dTopLeft" in source["dashboard.py"]
      and "a2dBottomCenter" in source["dashboard.py"])

for label in ["Total Spaces", "Occupied Spaces", "Available Spaces",
              "Occupancy", "Facility Status"]:
    check("dashboard displays " + label, label in source["dashboard.py"])

excluded_tokens = [
    "CollisionTraverser", "PathFind", "socket", "load/save", "payment",
]
excluded_hits = [token for token in excluded_tokens if token in all_source]
check("excluded subsystems are not implemented", not excluded_hits, excluded_hits)

debug_hits = []
for filename, text in source.items():
    for marker in ("TODO", "FIXME", "breakpoint(", "pdb.set_trace"):
        if marker in text:
            debug_hits.append((filename, marker))
check("shipped source has no TODO, FIXME, or debugger markers", not debug_hits,
      debug_hits)

requirements = read_project("requirements.txt")
check("Panda3D dependency is intentionally pinned",
      re.search(r"^panda3d==1\.10\.16$", requirements, re.M) is not None)


failures = [result for result in results if not result[1]]
print("\n==================== STATIC SUMMARY ====================", flush=True)
print("total=%d  passed=%d  failed=%d"
      % (len(results), len(results) - len(failures), len(failures)), flush=True)
for name, _ok, detail in failures:
    print("  FAIL: %s   >> %s" % (name, detail), flush=True)
print("=======================================================", flush=True)
sys.exit(1 if failures else 0)
