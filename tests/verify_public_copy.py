"""Assemble and verify the sanitized standalone LotWatch repository layout."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
WORKSPACE_PROJECT = HERE.parent / "project"
PROJECT = WORKSPACE_PROJECT if WORKSPACE_PROJECT.is_dir() else HERE.parent

PROJECT_FILES = [
    ".gitignore", "Config.prc", "README.md", "requirements.txt",
    "theme.py", "geometry.py", "lot.py", "gate.py", "vehicles.py",
    "dashboard.py", "main.py",
]
TEST_FILES = [
    ".gitignore", "run_all.py", "test_static.py", "test_logic.py",
    "test_smoke.py", "test_soak.py", "capture.py", "verify_public_copy.py",
]
PRIVATE_MARKERS = [
    "TASK" + "-BRIEF", "REMEDIATION" + "-PROMPT", "EXECUTION" + "-LOG",
    "BUILD" + "-ORDER", "QUALITY" + "-REPORT", "VAG" + "ON", "FEA" + "THER",
]
MACHINE_PATH = re.compile(r"[A-Za-z]:\\")


def copy_public_tree(destination):
    for name in PROJECT_FILES:
        shutil.copy2(PROJECT / name, destination / name)
    shutil.copytree(PROJECT / "docs", destination / "docs")

    tests_destination = destination / "tests"
    tests_destination.mkdir()
    for name in TEST_FILES:
        shutil.copy2(HERE / name, tests_destination / name)


def validate_public_tree(root):
    problems = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if path.suffix.lower() in {".pyc", ".pyo", ".log", ".zip", ".7z", ".rar"}:
            problems.append(relative + ": generated artifact")
        if "__pycache__" in path.parts:
            problems.append(relative + ": cache path")
        if path.suffix.lower() in {".py", ".md", ".txt", ".prc", ".json"} or path.name == ".gitignore":
            text = path.read_text(encoding="utf-8")
            for marker in PRIVATE_MARKERS:
                if marker in text:
                    problems.append(relative + ": private marker " + marker)
            if relative != "tests/verify_public_copy.py" and MACHINE_PATH.search(text):
                problems.append(relative + ": machine-specific absolute path")
    if problems:
        raise AssertionError("public-copy validation failed:\n" + "\n".join(problems))


def main():
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(prefix="lotwatch-public-") as temp:
        root = Path(temp)
        copy_public_tree(root)
        validate_public_tree(root)
        completed = subprocess.run(
            [sys.executable, "-B", str(root / "tests" / "run_all.py")],
            cwd=root,
            env=environment,
            check=False,
        )
        if completed.returncode != 0:
            return completed.returncode
        validate_public_tree(root)
    print("PASS | sanitized standalone public copy", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
