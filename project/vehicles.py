"""LotWatch - arriving vehicles and the vehicle manager.

A Vehicle is a small multi-cube car (body, cabin, windshield, head / tail lights,
wheels) that drives itself through a fixed lifecycle. VehicleManager spawns cars
continuously, asks the lot for a free bay, drives each car's state machine, keeps
the entrance gate's demand up to date, and reports lifecycle events. All motion
is arithmetic (pos += dir * speed * dt), so it is frame-rate independent and
single-steppable in the headless harness; every node a car creates is removed in
destroy(), so reset leaks nothing.

State machine:
    QUEUEING  - waiting at the entrance for an open bay and gate
    ENTERING  - driving in along the lane and turning into the assigned bay
    PARKED    - sitting in the bay for a dwell period
    LEAVING   - pulling out and driving to the exit (the bay frees as it clears)
    DONE      - removed from the lot
"""

import math

import theme
from geometry import make_box

QUEUEING = "QUEUEING"
ENTERING = "ENTERING"
PARKED = "PARKED"
LEAVING = "LEAVING"
DONE = "DONE"


def _heading_to(dx, dy):
    """Heading (deg) that aligns the car's forward (+Y) with direction (dx, dy)."""
    return math.degrees(math.atan2(-dx, dy))


class Vehicle:
    _counter = 0

    def __init__(self, parent, tint):
        Vehicle._counter += 1
        self.id = Vehicle._counter
        self.root = parent.attachNewNode("vehicle_%d" % self.id)

        self.x = theme.SPAWN_X
        self.y = theme.INBOUND_Y
        self.heading = -90.0            # facing +X (driving into the lot)
        self._apply()
        self._build_body(tint)

        self.state = QUEUEING
        self.assigned_index = None
        self.path = []
        self.seg = 0
        self.dwell = 0.0
        self.vacated = False

    def _build_body(self, tint):
        make_box(self.root, "body", size=(1.5, 3.0, 0.7), pos=(0, 0, 0.55), color=tint)
        make_box(self.root, "cabin", size=(1.25, 1.5, 0.6), pos=(0, -0.15, 1.15),
                 color=theme.VEHICLE_CABIN)
        make_box(self.root, "glass", size=(1.05, 0.1, 0.45), pos=(0, 0.62, 1.12),
                 color=theme.VEHICLE_GLASS)
        for i, sx in enumerate((-0.5, 0.5)):       # head lights (front, +Y)
            make_box(self.root, "hl_%d" % i, size=(0.28, 0.16, 0.22),
                     pos=(sx, 1.52, 0.55), color=theme.LIGHT_FRONT)
        for i, sx in enumerate((-0.5, 0.5)):       # tail lights (rear, -Y)
            make_box(self.root, "tl_%d" % i, size=(0.28, 0.16, 0.22),
                     pos=(sx, -1.52, 0.55), color=theme.LIGHT_REAR)
        for i, (sx, sy) in enumerate([(-0.8, 1.0), (0.8, 1.0),
                                      (-0.8, -1.0), (0.8, -1.0)]):
            make_box(self.root, "wheel_%d" % i, size=(0.34, 0.8, 0.42),
                     pos=(sx, sy, 0.28), color=theme.WHEEL)

    # -- motion -------------------------------------------------------------
    def _apply(self):
        self.root.setPos(self.x, self.y, 0.0)
        self.root.setH(self.heading)

    def move_toward(self, tx, ty, dt):
        """Step toward (tx, ty); return True on arrival. Sets heading from the
        movement direction."""
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy)
        step = theme.DRIVE_SPEED * dt
        if dist <= step or dist < 1e-5:
            self.x, self.y = tx, ty
            self._apply()
            return True
        self.x += dx / dist * step
        self.y += dy / dist * step
        self.heading = _heading_to(dx, dy)
        self._apply()
        return False

    def follow_path(self, dt):
        """Advance along self.path; return True when the last waypoint is reached."""
        if self.seg >= len(self.path):
            return True
        tx, ty = self.path[self.seg]
        if self.move_toward(tx, ty, dt):
            self.seg += 1
        return self.seg >= len(self.path)

    def at_point(self, tx, ty, tol=0.3):
        return math.hypot(tx - self.x, ty - self.y) <= tol

    def begin_path(self, path):
        self.path = path
        self.seg = 0

    def destroy(self):
        self.root.removeNode()


class VehicleManager:
    def __init__(self, parent, rng, lot, gate):
        self.parent = parent
        self.rng = rng
        self.lot = lot
        self.gate = gate
        self.active = []           # all live vehicles, in spawn order
        self.assigned_log = []     # bay indices assigned, in order
        self.spawn_count = 0
        self._spawn_timer = 0.0
        self._tint_cursor = 0

    def clear(self):
        for v in list(self.active):
            v.destroy()
        self.active = []
        self.assigned_log = []
        self.spawn_count = 0
        self._spawn_timer = 0.0
        self._tint_cursor = 0

    # -- spawning -----------------------------------------------------------
    def _spawn_one(self):
        tint = theme.VEHICLE_TINTS[self._tint_cursor % len(theme.VEHICLE_TINTS)]
        self._tint_cursor += 1
        v = Vehicle(self.parent, tint)
        self.active.append(v)
        self.spawn_count += 1
        return v

    # -- paths --------------------------------------------------------------
    def _enter_path(self, index):
        s = self.lot.spaces[index]
        return [
            (theme.GATE_X + theme.GATE_CLEAR_MARGIN + 0.5, theme.INBOUND_Y),
            (s.x, theme.INBOUND_Y),
            (s.x, s.y),
        ]

    def _exit_path(self, index):
        s = self.lot.spaces[index]
        return [
            (s.x, theme.OUTBOUND_Y),
            (theme.EXIT_X, theme.OUTBOUND_Y),
        ]

    def _queue_x(self, slot):
        return theme.FRONT_HOLD_X - slot * theme.QUEUE_SPACING

    def _entering_targets(self):
        """Bay targets already in use by cars that have not parked yet."""
        return {
            v.assigned_index for v in self.active
            if v.state == ENTERING and v.assigned_index is not None
        }

    # -- per-frame ----------------------------------------------------------
    def update(self, dt):
        """Drive every vehicle's state machine, set the gate demand, and spawn.
        Returns a list of lifecycle events (mostly for tests / future hooks)."""
        events = []
        queue = [v for v in self.active if v.state == QUEUEING]
        gate_demand = 0

        for v in list(self.active):
            if v.state == QUEUEING:
                slot = queue.index(v)
                tx = self._queue_x(slot)
                v.move_toward(tx, theme.INBOUND_Y, dt)
                free = self.lot.free_indices(self._entering_targets())
                if slot == 0 and free:
                    gate_demand += 1
                    if self.gate.is_open and v.at_point(tx, theme.INBOUND_Y):
                        v.assigned_index = self.rng.choice(free)
                        self.assigned_log.append(v.assigned_index)
                        v.begin_path(self._enter_path(v.assigned_index))
                        v.state = ENTERING
                        events.append(("admit", v))

            elif v.state == ENTERING:
                if v.x <= theme.GATE_X + theme.GATE_CLEAR_MARGIN:
                    gate_demand += 1      # still passing the gate; keep it up
                if v.follow_path(dt):
                    s = self.lot.spaces[v.assigned_index]
                    self.lot.occupy(v.assigned_index, v)
                    v.heading = s.heading
                    v._apply()
                    v.state = PARKED
                    v.dwell = self.rng.uniform(theme.DWELL_MIN, theme.DWELL_MAX)
                    events.append(("parked", v))

            elif v.state == PARKED:
                v.dwell -= dt
                if v.dwell <= 0.0:
                    v.begin_path(self._exit_path(v.assigned_index))
                    v.vacated = False
                    v.state = LEAVING
                    events.append(("leaving", v))

            elif v.state == LEAVING:
                done = v.follow_path(dt)
                if (not v.vacated) and v.seg >= 1:
                    # the car has cleared the bay onto the outbound lane: free it
                    self.lot.vacate(v.assigned_index)
                    v.vacated = True
                    events.append(("vacated", v))
                if done:
                    v.state = DONE

            if v.state == DONE:
                v.destroy()
                self.active.remove(v)
                events.append(("despawned", v))

        self.gate.set_demand(gate_demand)

        # continuous automatic spawning (no manual trigger)
        self._spawn_timer -= dt
        if self._spawn_timer <= 0.0:
            if len(queue) < theme.QUEUE_CAP and len(self.active) < theme.MAX_VEHICLES:
                self._spawn_one()
            self._spawn_timer += theme.SPAWN_INTERVAL

        return events
