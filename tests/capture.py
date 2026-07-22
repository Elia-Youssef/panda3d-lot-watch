"""Generate deterministic real-window LotWatch visual-review captures.

Usage from the LotWatch directory:

    python -B tests/capture.py tests/_screens

An explicit output directory is required so raw QA captures never land in the
runtime project by accident.
"""

import random
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
WORKSPACE_PROJECT = HERE.parent / "project"
PROJECT = WORKSPACE_PROJECT if WORKSPACE_PROJECT.is_dir() else HERE.parent
sys.path.insert(0, str(PROJECT))

if len(sys.argv) != 2:
    print("usage: python -B tests/capture.py <output_dir>", file=sys.stderr)
    sys.exit(2)

OUTPUT = Path(sys.argv[1]).resolve()
OUTPUT.mkdir(parents=True, exist_ok=True)

from panda3d.core import Filename, PNMImage, WindowProperties

import main as app_module


app = app_module.LotWatch()
app.rng = random.Random(20260627)
app.vehicles.rng = app.rng


def advance(seconds, fps=60):
    for _ in range(int(seconds * fps)):
        app.step(1.0 / fps)
        app.graphicsEngine.renderFrame()


def advance_until(predicate, timeout=90.0, fps=60):
    for _ in range(int(timeout * fps)):
        app.step(1.0 / fps)
        app.graphicsEngine.renderFrame()
        if predicate():
            return True
    return False


def grab(tag):
    app.graphicsEngine.renderFrame()
    path = OUTPUT / ("lotwatch_%s.png" % tag)
    saved = app.win.saveScreenshot(Filename.fromOsSpecific(str(path)))
    image = PNMImage()
    readable = path.is_file() and image.read(Filename.fromOsSpecific(str(path)))
    if not saved or not readable or image.getXSize() < 1 or image.getYSize() < 1:
        raise RuntimeError("failed to save a readable screenshot: %s" % path)
    total, occupied, available, pct, status = app.lot.counts()
    print("shot=%s size=%dx%d total=%d occupied=%d available=%d pct=%d%% status=%s active=%d gate=%.1f"
          % (tag, image.getXSize(), image.getYSize(), total, occupied, available,
             int(round(pct)), status, len(app.vehicles.active), app.gate.angle),
          flush=True)


try:
    grab("01_initial")

    if not advance_until(lambda: app.gate.is_open
                         and any(v.state == "ENTERING" for v in app.vehicles.active)):
        raise RuntimeError("gate-entry state was not reached")
    grab("02_gate_entry")

    if not advance_until(lambda: app.lot.counts()[1] >= 8):
        raise RuntimeError("filling state was not reached")
    grab("03_filling")

    if not advance_until(lambda: app.lot.counts()[4] == "FULL"):
        raise RuntimeError("FULL state was not reached")
    grab("04_full")

    square = WindowProperties()
    square.setSize(900, 900)
    app.win.requestProperties(square)
    advance(0.5)
    grab("05_full_square")

    widescreen = WindowProperties()
    widescreen.setSize(1280, 720)
    app.win.requestProperties(widescreen)
    advance(0.5)

    if not advance_until(lambda: app.lot.counts()[4] == "AVAILABLE"):
        raise RuntimeError("turnover state was not reached")
    grab("06_turnover")

    app.reset()
    grab("07_reset")
finally:
    app.destroy()

print("PASS | deterministic visual captures written to %s" % OUTPUT, flush=True)
sys.exit(0)
