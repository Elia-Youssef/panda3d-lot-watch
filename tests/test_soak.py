"""LotWatch deterministic soak, frame-rate, hitch, and reset-leak checks."""

import random
import sys
from pathlib import Path

from panda3d.core import loadPrcFileData


loadPrcFileData("", "window-type offscreen")
loadPrcFileData("", "audio-library-name null")
loadPrcFileData("", "notify-level-error error")

HERE = Path(__file__).resolve().parent
WORKSPACE_PROJECT = HERE.parent / "project"
PROJECT = WORKSPACE_PROJECT if WORKSPACE_PROJECT.is_dir() else HERE.parent
sys.path.insert(0, str(PROJECT))

import main as app_module
import theme
from direct.interval.IntervalManager import ivalMgr
from lot import Space
from vehicles import ENTERING


results = []


def check(name, condition, detail=""):
    ok = bool(condition)
    results.append((name, ok, detail))
    line = ("PASS" if ok else "FAIL") + " | " + name
    if not ok and detail:
        line += "   >> " + str(detail)
    print(line, flush=True)


def reseed(app, value):
    app.rng = random.Random(value)
    app.vehicles.rng = app.rng


def invariants(app):
    total, occupied, available, _pct, status = app.lot.counts()
    if not (total == theme.TOTAL and 0 <= occupied <= total
            and occupied + available == total):
        return False
    if status != ("FULL" if occupied == total else "AVAILABLE"):
        return False
    entering = [vehicle.assigned_index for vehicle in app.vehicles.active
                if vehicle.state == ENTERING]
    if len(entering) != len(set(entering)):
        return False
    for space in app.lot.spaces:
        if space.state == Space.OCCUPIED:
            if (space.occupant not in app.vehicles.active
                    or space.occupant.assigned_index != space.index):
                return False
        elif space.occupant is not None:
            return False
    return (len(app.vehicles.active) <= theme.MAX_VEHICLES
            and sum(v.state == "QUEUEING" for v in app.vehicles.active)
            <= theme.QUEUE_CAP)


def baseline(app):
    return (
        app.world_root.findAllMatches("**").getNumPaths(),
        app.aspect2d.findAllMatches("**").getNumPaths(),
        len(app.taskMgr.getAllTasks()),
        tuple(sorted(app.getAllAccepting())),
        ivalMgr.getNumIntervals(),
        app.render.findAllMatches("**/+CollisionNode").getNumPaths(),
    )


app = app_module.LotWatch()

# Prove main.step preserves every second of a long frame through fixed ticks.
class RecordingVehicles:
    def __init__(self):
        self.elapsed = 0.0
        self.chunks = []

    def update(self, dt):
        self.elapsed += dt
        self.chunks.append(dt)
        return []


class RecordingGate:
    def __init__(self):
        self.elapsed = 0.0
        self.chunks = []

    def update(self, dt):
        self.elapsed += dt
        self.chunks.append(dt)


real_vehicles = app.vehicles
real_gate = app.gate
recording_vehicles = RecordingVehicles()
recording_gate = RecordingGate()
app.vehicles = recording_vehicles
app.gate = recording_gate
app.step(0.37)
check("long frames preserve processed plus pending elapsed time",
      abs(recording_vehicles.elapsed + app._time_accumulator - 0.37) < 1e-12
      and abs(recording_gate.elapsed + app._time_accumulator - 0.37) < 1e-12,
      (recording_vehicles.elapsed, recording_gate.elapsed, app._time_accumulator))
check("long frames use one fixed simulation tick",
      recording_vehicles.chunks
      and all(abs(chunk - theme.SIM_STEP) < 1e-12
              for chunk in recording_vehicles.chunks),
      recording_vehicles.chunks)
app.vehicles = real_vehicles
app.gate = real_gate

# Thirty simulated minutes over three deterministic seeds.
for seed in (20260627, 20260628, 20260629):
    app.reset()
    reseed(app, seed)
    full_seen = False
    turnover_seen = False
    assignment_counts = {}
    valid = True
    for _ in range(600 * 20):
        events = app.step(1.0 / 20.0)
        valid &= invariants(app)
        status = app.lot.counts()[4]
        if status == "FULL":
            full_seen = True
        if full_seen and status == "AVAILABLE":
            turnover_seen = True
        for name, vehicle in events:
            if name == "admit":
                assignment_counts[vehicle.assigned_index] = (
                    assignment_counts.get(vehicle.assigned_index, 0) + 1)
    check("10-minute seed %d preserves all invariants" % seed, valid)
    check("10-minute seed %d reaches FULL and turnover" % seed,
          full_seen and turnover_seen, (full_seen, turnover_seen))
    check("10-minute seed %d reuses capacity across the lot" % seed,
          len(assignment_counts) >= 2 and max(assignment_counts.values()) >= 2,
          assignment_counts)

# Multiple render-rate schedules must reach the same state at the same elapsed time.
rate_signatures = {}
for fps in (10, 15, 20, 30, 60, 120):
    app.reset()
    reseed(app, 20260627)
    valid = True
    full_seen = False
    turnover_seen = False
    for _ in range(90 * fps):
        app.step(1.0 / fps)
        valid &= invariants(app)
        status = app.lot.counts()[4]
        full_seen |= status == "FULL"
        turnover_seen |= full_seen and status == "AVAILABLE"
    check("%d fps schedule stays valid and completes a turnover cycle" % fps,
          valid and full_seen and turnover_seen,
          (valid, full_seen, turnover_seen, app.vehicles.spawn_count))
    rate_signatures[fps] = (
        app.vehicles.spawn_count,
        tuple(app.vehicles.assigned_log),
        app.lot.counts(),
        round(app.gate.angle, 9),
        tuple((vehicle.state, vehicle.assigned_index,
               round(vehicle.x, 9), round(vehicle.y, 9),
               round(vehicle.dwell, 9), vehicle.seg, vehicle.vacated)
              for vehicle in app.vehicles.active),
    )

reference_signature = rate_signatures[10]
check("10-120 fps schedules produce an identical lifecycle signature",
      all(signature == reference_signature
          for signature in rate_signatures.values()),
      {fps: (signature[0], len(signature[1]), signature[2])
       for fps, signature in rate_signatures.items()})

app.reset()
reseed(app, 20260627)
hitch_schedule = [0.016] * 120 + [0.4] + [0.033] * 240 + [0.25] + [0.05] * 1200
valid = True
for dt in hitch_schedule:
    app.step(dt)
    valid &= invariants(app)
check("mixed hitch schedule preserves accounting and state integrity", valid)

# Exact reset baselines after repeated active simulation.
app.reset()
reseed(app, 20260627)
clean = baseline(app)
for index in range(100):
    for _ in range(20 + index % 80):
        app.step(1.0 / 30.0)
    app.reset()
check("100 active resets preserve exact nodes, tasks, events, intervals, and collisions",
      baseline(app) == clean, (clean, baseline(app)))

app.destroy()

failures = [result for result in results if not result[1]]
print("\n===================== SOAK SUMMARY =====================", flush=True)
print("total=%d  passed=%d  failed=%d"
      % (len(results), len(results) - len(failures), len(failures)), flush=True)
for name, _ok, detail in failures:
    print("  FAIL: %s   >> %s" % (name, detail), flush=True)
print("=======================================================", flush=True)
sys.exit(1 if failures else 0)
