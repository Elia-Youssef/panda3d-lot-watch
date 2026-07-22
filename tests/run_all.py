"""Run every non-interactive LotWatch verification suite in a fixed order."""

import os
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
SUITES = ["test_static.py", "test_logic.py", "test_smoke.py", "test_soak.py"]
environment = os.environ.copy()
environment["PYTHONDONTWRITEBYTECODE"] = "1"

for suite in SUITES:
    command = [sys.executable, "-B", str(HERE / suite)]
    print("RUN | " + " ".join(command), flush=True)
    completed = subprocess.run(command, env=environment, check=False)
    if completed.returncode != 0:
        print("FAIL | %s exited %d" % (suite, completed.returncode), flush=True)
        sys.exit(completed.returncode)

print("PASS | all %d LotWatch automated suites" % len(SUITES), flush=True)
sys.exit(0)
