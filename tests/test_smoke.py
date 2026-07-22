"""LotWatch offscreen launch, task-loop, input, and clean-shutdown smoke test."""

import random
import sys
from pathlib import Path

from panda3d.core import ClockObject, loadPrcFileData


loadPrcFileData("", "window-type offscreen")
loadPrcFileData("", "audio-library-name null")
loadPrcFileData("", "notify-level-error error")

HERE = Path(__file__).resolve().parent
WORKSPACE_PROJECT = HERE.parent / "project"
PROJECT = WORKSPACE_PROJECT if WORKSPACE_PROJECT.is_dir() else HERE.parent
sys.path.insert(0, str(PROJECT))

import main as app_module
from direct.showbase.MessengerGlobal import messenger


app = app_module.LotWatch()
app.rng = random.Random(20260627)
app.vehicles.rng = app.rng
app.clock.setMode(ClockObject.MNonRealTime)
app.clock.setDt(1.0 / 60.0)

try:
    for _ in range(900):
        app.taskMgr.step()
        app.graphicsEngine.renderFrame()

    if app.vehicles.spawn_count < 2:
        raise AssertionError("registered task did not sustain automatic spawning")
    if not any(vehicle.assigned_index is not None for vehicle in app.vehicles.active):
        raise AssertionError("no vehicle entered the parking workflow")

    messenger.send("r")
    if app.vehicles.active or app.lot.counts()[1] != 0:
        raise AssertionError("R event did not restore the empty state")
    if app.dashboard.status_val.getText() != "AVAILABLE":
        raise AssertionError("dashboard status did not reset")
finally:
    app.destroy()

print("PASS | offscreen launch, task loop, R input, render, and clean destroy", flush=True)
sys.exit(0)
