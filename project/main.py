"""LotWatch: Parking Occupancy Monitor - a continuous parking-facility sim.

Run with:  python main.py

A small parking facility runs forever. Cars arrive at the entrance, the barrier
lifts, each car is assigned a free bay and parks, dwells a while, then leaves so
its bay can be reused. A live dashboard shows the total, occupied and available
bays, the occupancy percentage and the facility status (AVAILABLE / FULL), and
updates in real time as cars arrive, park and depart. There is no score and no
win or loss: it is a monitoring prototype, not a game. Press R (or click RESET)
to clear every car and restore the lot to its empty starting state.

Modules (leaf first): theme (constants) -> geometry (primitives + camera/light)
-> lot (spaces + the occupancy source of truth) -> gate (entrance barrier) ->
vehicles (cars + manager) -> dashboard (2D overlay) -> main (this file).
"""

import os
import random

from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    WindowProperties, ClockObject, Filename, loadPrcFile, loadPrcFileData,
)

# Load Config.prc from next to this file (cwd-independent), then name the window
# before it opens so the title is correct from the first frame.
_HERE = os.path.dirname(os.path.abspath(__file__))
_PRC = os.path.join(_HERE, "Config.prc")
if os.path.exists(_PRC):
    loadPrcFile(Filename.fromOsSpecific(_PRC))
loadPrcFileData("", "window-title LotWatch - Parking Occupancy Monitor")

import theme
from geometry import setup_camera, setup_lighting
from lot import ParkingLot
from gate import Gate
from vehicles import VehicleManager
from dashboard import Dashboard


class LotWatch(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)

        self.rng = random.Random()
        self.clock = ClockObject.getGlobalClock()
        self._time_accumulator = 0.0
        self.setBackgroundColor(*theme.SCREEN_BG)
        self._setup_window()

        # the world is built once and reused; only vehicles are created/destroyed
        self.world_root = self.render.attachNewNode("world_root")
        setup_camera(self)
        setup_lighting(self.world_root)

        self.lot = ParkingLot(self.world_root)
        self.gate = Gate(self.world_root)
        self.vehicles = VehicleManager(self.world_root, self.rng, self.lot, self.gate)
        self.dashboard = Dashboard(self)

        self.accept("r", self.reset)
        self.accept("escape", self.userExit)

        # one persistent per-frame task; reset never adds another
        self.taskMgr.add(self.update, "lot-update")
        self._push_dashboard()

    def _setup_window(self):
        # requestProperties exists on a real graphics window; guard it so the
        # sim also constructs under an offscreen buffer (the test harness).
        if hasattr(self.win, "requestProperties"):
            props = WindowProperties()
            props.setTitle("LotWatch - Parking Occupancy Monitor")
            self.win.requestProperties(props)

    # -- in-application reset ----------------------------------------------
    def reset(self):
        """Clear every car and restore the lot to its empty starting state,
        without recreating any node, task or widget."""
        self.vehicles.clear()
        self.lot.reset()
        self.gate.reset()
        self.rng = random.Random()
        self.vehicles.rng = self.rng
        self._time_accumulator = 0.0
        self._push_dashboard()

    # -- per-frame ----------------------------------------------------------
    def step(self, dt):
        """Advance the simulation by dt seconds (separated from update so the
        headless harness can drive it deterministically). Elapsed time is stored
        in an accumulator and consumed in fixed ticks, so render rate cannot
        change waypoint or lifecycle timing."""
        dt = max(0.0, float(dt))
        self._time_accumulator += dt
        tick_count = int((self._time_accumulator + 1e-12) / theme.SIM_STEP)
        events = []
        for _ in range(tick_count):
            events.extend(self.vehicles.update(theme.SIM_STEP))
            self.gate.update(theme.SIM_STEP)
        self._time_accumulator -= tick_count * theme.SIM_STEP
        if abs(self._time_accumulator) < 1e-12:
            self._time_accumulator = 0.0
        self._push_dashboard()
        return events

    def update(self, task):
        self.step(self.clock.getDt())
        return task.cont

    def _push_dashboard(self):
        total, occ, avail, pct, status = self.lot.counts()
        self.dashboard.update_metrics(total, occ, avail, pct, status)


if __name__ == "__main__":
    LotWatch().run()
