"""LotWatch deterministic offscreen integration checks.

Run from the LotWatch directory:

    python -B tests/test_logic.py

The suite exercises natural lifecycle events, dashboard synchronization, gate
response, input callbacks, reset from every live state, and exact leak baselines.
"""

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
import theme
from direct.interval.IntervalManager import ivalMgr
from direct.showbase.MessengerGlobal import messenger
from lot import Space
from vehicles import ENTERING, LEAVING, PARKED, QUEUEING


SEED = 20260627
results = []


def check(name, condition, detail=""):
    ok = bool(condition)
    results.append((name, ok, detail))
    line = ("PASS" if ok else "FAIL") + " | " + name
    if not ok and detail:
        line += "   >> " + str(detail)
    print(line, flush=True)


def reseed(app, value=SEED):
    app.rng = random.Random(value)
    app.vehicles.rng = app.rng


def step_frames(app, frames, dt=1.0 / 60.0):
    events = []
    for _ in range(frames):
        events.extend(app.step(dt))
    return events


def until(app, predicate, limit=12000, dt=1.0 / 60.0):
    events = []
    for _ in range(limit):
        events.extend(app.step(dt))
        if predicate():
            return True, events
    return False, events


def scene_baseline(app):
    return {
        "world": app.world_root.findAllMatches("**").getNumPaths(),
        "overlay": app.aspect2d.findAllMatches("**").getNumPaths(),
        "tasks": len(app.taskMgr.getAllTasks()),
        "events": tuple(sorted(app.getAllAccepting())),
        "intervals": ivalMgr.getNumIntervals(),
        "collisions": app.render.findAllMatches("**/+CollisionNode").getNumPaths(),
    }


def assert_clean_reset(app, label, baseline):
    total, occupied, available, pct, status = app.lot.counts()
    checks = {
        "counts": (total, occupied, available, round(pct), status)
                  == (theme.TOTAL, 0, theme.TOTAL, 0, "AVAILABLE"),
        "spaces": all(space.state == Space.FREE and space.occupant is None
                      for space in app.lot.spaces),
        "vehicles": not app.vehicles.active,
        "dashboard": (
            app.dashboard.total_val.getText(), app.dashboard.occ_val.getText(),
            app.dashboard.avail_val.getText(), app.dashboard.pct_val.getText(),
            app.dashboard.status_val.getText(),
        ) == (str(theme.TOTAL), "0", str(theme.TOTAL), "0%", "AVAILABLE"),
        "scene": scene_baseline(app) == baseline,
    }
    check(label + " restores empty state, HUD, and exact leak baseline",
          all(checks.values()), checks)


app = app_module.LotWatch()
app.clock.setMode(ClockObject.MNonRealTime)
app.clock.setDt(1.0 / 60.0)
reseed(app)

# Basic wiring and geometry.
check("lot has the configured total", len(app.lot.spaces) == theme.TOTAL)
check("spaces expose only FREE and OCCUPIED states",
      not hasattr(Space, "RESERVED") and {Space.FREE, Space.OCCUPIED} == {0, 1})
check("all bays start free", all(space.state == Space.FREE for space in app.lot.spaces))
check("exactly one lot-update task", len(app.taskMgr.getTasksNamed("lot-update")) == 1)
check("R and Escape event bindings are active",
      app.isAccepting("r") and app.isAccepting("escape"))


def overlaps(first, second):
    return (abs(first.x - second.x) < theme.SPACE_W - 1e-6
            and abs(first.y - second.y) < theme.SPACE_L - 1e-6)


overlap_pairs = [
    (i, j) for i in range(len(app.lot.spaces))
    for j in range(i + 1, len(app.lot.spaces))
    if overlaps(app.lot.spaces[i], app.lot.spaces[j])
]
check("marked bay geometry does not overlap", not overlap_pairs and theme.GAP > 0,
      overlap_pairs[:4])

# Prove the registered task advances the real application update wrapper.
spawn_before = app.vehicles.spawn_count
for _ in range(180):
    app.taskMgr.step()
check("task manager drives continuous automatic spawning",
      app.vehicles.spawn_count > spawn_before, app.vehicles.spawn_count)

# Natural assignment, parking, departure, release, reuse, FULL, turnover, and HUD.
app.reset()
reseed(app)
event_names = []
vacated_indices = []
dashboard_synced = True
accounting_synced = True
target_unique = True
occupants_valid = True
gate_open_seen = False
gate_closed_after_open = False
full_seen = False
available_after_full = False

for _ in range(120 * 60):
    frame_events = app.step(1.0 / 60.0)
    event_names.extend(name for name, _vehicle in frame_events)
    vacated_indices.extend(vehicle.assigned_index for name, vehicle in frame_events
                           if name == "vacated")

    total, occupied, available, pct, status = app.lot.counts()
    accounting_synced &= (0 <= occupied <= total
                          and occupied + available == total)
    dashboard_synced &= (
        app.dashboard.total_val.getText() == str(total)
        and app.dashboard.occ_val.getText() == str(occupied)
        and app.dashboard.avail_val.getText() == str(available)
        and app.dashboard.pct_val.getText() == "%d%%" % int(round(pct))
        and app.dashboard.status_val.getText() == status
    )

    entering = [vehicle.assigned_index for vehicle in app.vehicles.active
                if vehicle.state == ENTERING]
    target_unique &= len(entering) == len(set(entering))
    for space in app.lot.spaces:
        if space.state == Space.OCCUPIED:
            occupants_valid &= (space.occupant in app.vehicles.active
                                and space.occupant.assigned_index == space.index)
        else:
            occupants_valid &= space.occupant is None

    if app.gate.is_open:
        gate_open_seen = True
    if gate_open_seen and app.gate.angle <= 1.0:
        gate_closed_after_open = True
    if status == "FULL":
        full_seen = True
    if full_seen and status == "AVAILABLE":
        available_after_full = True

check("natural run includes admit, park, leave, vacate, and despawn events",
      {"admit", "parked", "leaving", "vacated", "despawned"}.issubset(event_names),
      sorted(set(event_names)))
check("first ten assignments use at least two distinct bays",
      len(app.vehicles.assigned_log) >= 10
      and len(set(app.vehicles.assigned_log[:10])) >= 2,
      app.vehicles.assigned_log[:10])
check("natural departures release and later reuse bays",
      any(app.vehicles.assigned_log.count(index) >= 2
          for index in set(vacated_indices)),
      {"vacated": vacated_indices[:10], "assignments": app.vehicles.assigned_log[-20:]})
check("accounting stays exact throughout the lifecycle", accounting_synced)
check("dashboard follows lifecycle counts every frame", dashboard_synced)
check("entering cars never share a target", target_unique)
check("occupied spaces retain a valid active occupant", occupants_valid)
check("FULL is reached organically and returns to AVAILABLE",
      full_seen and available_after_full, (full_seen, available_after_full))
check("gate visibly opens and later closes under natural demand",
      gate_open_seen and gate_closed_after_open,
      (gate_open_seen, gate_closed_after_open, app.gate.angle))

# Negative elapsed time is safely ignored.
snapshot = [(vehicle.id, vehicle.x, vehicle.y, vehicle.state)
            for vehicle in app.vehicles.active]
app.step(-1.0)
check("negative elapsed time cannot move or advance vehicles",
      snapshot == [(vehicle.id, vehicle.x, vehicle.y, vehicle.state)
                   for vehicle in app.vehicles.active])

# Reset from every naturally reachable live state, through both callbacks.
app.reset()
reseed(app)
baseline = scene_baseline(app)

reached, _ = until(app, lambda: any(v.state == QUEUEING for v in app.vehicles.active))
messenger.send("r")
check("QUEUEING state is naturally reachable", reached)
assert_clean_reset(app, "R reset from QUEUEING", baseline)

reseed(app)
reached, _ = until(app, lambda: any(v.state == ENTERING for v in app.vehicles.active))
app.dashboard.reset_btn["command"]()
check("ENTERING state is naturally reachable", reached)
assert_clean_reset(app, "button reset from ENTERING", baseline)

reseed(app)
reached, _ = until(app, lambda: any(v.state == PARKED for v in app.vehicles.active))
messenger.send("r")
check("PARKED state is naturally reachable", reached)
assert_clean_reset(app, "R reset from PARKED", baseline)

reseed(app)
reached, _ = until(app, lambda: any(v.state == LEAVING for v in app.vehicles.active))
app.dashboard.reset_btn["command"]()
check("LEAVING state is naturally reachable", reached)
assert_clean_reset(app, "button reset from LEAVING", baseline)

reseed(app)
reached, _ = until(app, lambda: app.lot.counts()[4] == "FULL")
messenger.send("r")
check("FULL state is naturally reachable", reached)
assert_clean_reset(app, "R reset from FULL", baseline)

for _ in range(50):
    step_frames(app, 90)
    messenger.send("r")
assert_clean_reset(app, "50 repeated active resets", baseline)

app.destroy()

failures = [result for result in results if not result[1]]
print("\n==================== LOGIC SUMMARY ====================", flush=True)
print("total=%d  passed=%d  failed=%d"
      % (len(results), len(results) - len(failures), len(failures)), flush=True)
for name, _ok, detail in failures:
    print("  FAIL: %s   >> %s" % (name, detail), flush=True)
print("======================================================", flush=True)
sys.exit(1 if failures else 0)
