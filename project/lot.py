"""LotWatch - the parking spaces, the lot manager and the static scene.

ParkingLot is the single source of truth for occupancy: every dashboard number
comes from counts(), which derives total / occupied / available / percentage /
status straight from the bay states, so the display can never drift from reality.

A Space owns its painted outline, a state-tinted fill slab and a curb stop;
set_state recolours the fill on every transition (free = green, occupied = red).
Vehicles receive a target only when they begin entering. ParkingLot never holds
a separate reservation state or exposes booking behavior.

The static scene (asphalt, lane paint, perimeter wall, entrance / exit labels)
and the bays are built once and never torn down; only their fill colour changes,
and only vehicles are created and destroyed, so reset leaks nothing.
"""

import math

from panda3d.core import TextNode

import theme
from geometry import make_box, make_card, make_outline


class Space:
    FREE = 0
    OCCUPIED = 1

    def __init__(self, parent, index, x, y, heading):
        self.index = index
        self.x = x
        self.y = y
        self.heading = heading          # degrees a parked car faces (toward the curb)
        self.state = Space.FREE
        self.occupant = None

        self.root = parent.attachNewNode("space_%d" % index)
        self.root.setPos(x, y, 0.0)

        hw = theme.SPACE_W / 2.0
        hl = theme.SPACE_L / 2.0

        # state-tinted fill slab, just above the asphalt
        self.fill = make_card(
            self.root, "fill_%d" % index,
            frame=(-hw + 0.14, hw - 0.14, -hl + 0.14, hl - 0.14),
            pos=(0, 0, 0.02), color=theme.SPACE_FREE)
        self.fill.setLightOff()

        # white painted boundary
        make_outline(self.root, "outline_%d" % index, hw, hl,
                     pos=(0, 0, 0.03), color=theme.LINE_PAINT, thickness=0.12)

        # curb stop at the head (the side away from the aisle, in the car's
        # forward direction): +Y for a top-row bay (H=0), -Y for a bottom-row bay
        cs = 1.0 if math.cos(math.radians(heading)) >= 0 else -1.0
        self.curb = make_box(
            self.root, "curb_%d" % index,
            size=(theme.SPACE_W * 0.78, theme.CURB_D, theme.CURB_H),
            pos=(0, cs * (hl - theme.CURB_D), theme.CURB_H / 2.0),
            color=theme.CURB)

    def set_state(self, state):
        self.state = state
        c = theme.SPACE_OCCUPIED if state == Space.OCCUPIED else theme.SPACE_FREE
        self.fill.setColor(c[0], c[1], c[2], c[3])


class ParkingLot:
    def __init__(self, root):
        self.root = root.attachNewNode("parking_lot")
        build_static_scene(self.root)
        self.spaces = []
        self._build_spaces()

    def _build_spaces(self):
        # bottom row faces -Y (H=180); top row faces +Y (H=0)
        rows = [(-theme.ROW_Y, 180.0), (theme.ROW_Y, 0.0)]
        idx = 0
        for yc, heading in rows:
            for i in range(theme.COLS):
                x = theme.COL0_X + i * theme.PITCH
                self.spaces.append(Space(self.root, idx, x, yc, heading))
                idx += 1

    # -- occupancy operations (the single source of truth) ------------------
    def free_indices(self, excluded=()):
        """Return free bay indices except targets already used by entering cars."""
        excluded = set(excluded)
        return [s.index for s in self.spaces
                if s.state == Space.FREE and s.index not in excluded]

    def occupy(self, index, vehicle=None):
        s = self.spaces[index]
        if s.state != Space.FREE:
            raise ValueError("parking space %d is not free" % index)
        s.set_state(Space.OCCUPIED)
        s.occupant = vehicle

    def vacate(self, index):
        s = self.spaces[index]
        s.set_state(Space.FREE)
        s.occupant = None

    def counts(self):
        total = len(self.spaces)
        occupied = sum(1 for s in self.spaces if s.state == Space.OCCUPIED)
        available = total - occupied
        pct = (occupied / total * 100.0) if total else 0.0
        status = "FULL" if occupied >= total else "AVAILABLE"
        return total, occupied, available, pct, status

    def reset(self):
        for s in self.spaces:
            s.set_state(Space.FREE)
            s.occupant = None


def build_static_scene(root):
    """Asphalt, aisle paint, a low perimeter wall and entrance / exit labels.

    Built once and never modified, so it carries no per-frame or reset cost.
    """
    x0 = theme.SPAWN_X - 4.0
    x1 = theme.EXIT_X + 4.0
    y0 = -theme.ROW_Y - theme.SPACE_L / 2.0 - 3.0
    y1 = theme.ROW_Y + theme.SPACE_L / 2.0 + 3.0

    ground = make_card(root, "asphalt", frame=(x0, x1, y0, y1),
                       pos=(0, 0, 0.0), color=theme.ASPHALT)
    ground.setLightOff()

    # aisle edge stripes (mark the drive lane between the two rows)
    for yy in (-theme.AISLE / 2.0 + 0.1, theme.AISLE / 2.0 - 0.1):
        stripe = make_card(root, "aisle_stripe_%d" % int(yy * 10),
                           frame=(theme.GATE_X, theme.EXIT_X, yy - 0.05, yy + 0.05),
                           pos=(0, 0, 0.015), color=theme.LANE_PAINT)
        stripe.setLightOff()

    # low perimeter wall around the lot (four thin boxes) for facility structure
    wall_h = 0.6
    make_box(root, "wall_back", size=(x1 - x0, 0.4, wall_h),
             pos=((x0 + x1) / 2.0, y1, wall_h / 2.0), color=theme.WALL)
    make_box(root, "wall_front", size=(x1 - x0, 0.4, wall_h),
             pos=((x0 + x1) / 2.0, y0, wall_h / 2.0), color=theme.WALL)
    make_box(root, "wall_left", size=(0.4, y1 - y0, wall_h),
             pos=(x0, (y0 + y1) / 2.0, wall_h / 2.0), color=theme.WALL)
    make_box(root, "wall_right", size=(0.4, y1 - y0, wall_h),
             pos=(x1, (y0 + y1) / 2.0, wall_h / 2.0), color=theme.WALL)

    _ground_label(root, "ENTRANCE", (theme.GATE_X - 4.0, theme.INBOUND_Y - 2.4))
    _ground_label(root, "EXIT", (theme.EXIT_X - 3.0, theme.OUTBOUND_Y + 2.4))


def _ground_label(root, text, pos):
    """A flat text label on the asphalt, oriented to read from the camera."""
    node = TextNode("label_" + text)
    node.setText(text)
    node.setAlign(TextNode.ACenter)
    node.setTextColor(0.85, 0.86, 0.9, 1.0)
    np = root.attachNewNode(node)
    np.setPos(pos[0], pos[1], 0.02)
    np.setHpr(0, -90, 0)        # lay flat
    np.setScale(1.4)
    np.setLightOff()
    return np
