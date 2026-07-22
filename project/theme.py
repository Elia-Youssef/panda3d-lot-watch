"""LotWatch - shared palette, layout and timing constants.

One place for every colour, ground-plane position and tuning knob so the parking
facility stays consistent, is easy to retune, and can be extended without
restructuring. Colours are RGBA tuples in 0-1. Positions are
(x, y) on the ground plane; Panda3D is Z-up, so the lot is laid out in X-Y and Z
is height. A parked car faces its bay heading (degrees) via setH.
"""

# -- palette ------------------------------------------------------------------
SCREEN_BG    = (0.07, 0.09, 0.12, 1.0)   # background behind the facility
ASPHALT      = (0.16, 0.17, 0.20, 1.0)   # lot surface
LANE_PAINT   = (0.82, 0.74, 0.30, 1.0)   # yellow aisle guides
LINE_PAINT   = (0.90, 0.92, 0.95, 1.0)   # white bay outlines
CURB         = (0.78, 0.72, 0.28, 1.0)   # curb stops
WALL         = (0.28, 0.31, 0.37, 1.0)   # perimeter wall

SPACE_FREE     = (0.16, 0.55, 0.24, 1.0)  # green: available bay
SPACE_OCCUPIED = (0.62, 0.18, 0.18, 1.0)  # red: occupied bay

GATE_POST    = (0.85, 0.85, 0.88, 1.0)
GATE_ARM_A   = (0.90, 0.20, 0.20, 1.0)   # red arm stripe
GATE_ARM_B   = (0.95, 0.95, 0.95, 1.0)   # white arm stripe

# vehicle body tints (cycled for variety)
VEHICLE_TINTS = [
    (0.22, 0.46, 0.82, 1.0),
    (0.80, 0.30, 0.30, 1.0),
    (0.86, 0.70, 0.22, 1.0),
    (0.28, 0.66, 0.56, 1.0),
    (0.60, 0.36, 0.72, 1.0),
    (0.82, 0.82, 0.86, 1.0),
]
VEHICLE_CABIN = (0.14, 0.16, 0.20, 1.0)
VEHICLE_GLASS = (0.55, 0.75, 0.85, 1.0)
LIGHT_FRONT   = (1.00, 0.95, 0.70, 1.0)
LIGHT_REAR    = (0.85, 0.12, 0.12, 1.0)
WHEEL         = (0.08, 0.08, 0.10, 1.0)

# -- HUD / dashboard ----------------------------------------------------------
PANEL_FILL   = (0.10, 0.12, 0.16, 0.88)
PANEL_BORDER = (0.30, 0.70, 0.95, 0.95)
TEXT_MAIN    = (0.94, 0.96, 0.98, 1.0)
TEXT_DIM     = (0.62, 0.66, 0.72, 1.0)
TEXT_LABEL   = (0.55, 0.78, 0.95, 1.0)
STATUS_OK    = (0.35, 0.85, 0.45, 1.0)   # AVAILABLE
STATUS_FULL  = (0.95, 0.35, 0.35, 1.0)   # FULL

# -- lot layout ---------------------------------------------------------------
COLS  = 10
ROWS  = 2
TOTAL = COLS * ROWS              # 20 bays

SPACE_W = 2.4                    # bay width (along X)
SPACE_L = 4.0                    # bay depth (along Y, how far a car pulls in)
GAP     = 0.6                    # painted gap between adjacent bays (>0 => no overlap)
PITCH   = SPACE_W + GAP          # 3.0 centre-to-centre spacing
AISLE   = 6.5                    # drive lane width between the two rows

BANK_W = COLS * SPACE_W + (COLS - 1) * GAP   # 29.4 total bank width
COL0_X = -BANK_W / 2.0 + SPACE_W / 2.0       # -13.5 centre of column 0
ROW_Y  = AISLE / 2.0 + SPACE_L / 2.0         # 5.25 centre offset for each row
# bottom row centre = -ROW_Y (cars face -Y, H=180); top row = +ROW_Y (face +Y, H=0)

CURB_D = 0.30                    # curb-stop depth
CURB_H = 0.30                    # curb-stop height

# -- lanes / entrance / exit (ground-plane anchors) ---------------------------
INBOUND_Y  = -1.4                # travel lane for arriving cars
OUTBOUND_Y =  1.4                # travel lane for departing cars

GATE_X        = -17.0
FRONT_HOLD_X  = -19.5            # queue slot 0 (just left of the gate)
QUEUE_SPACING = 2.7
QUEUE_CAP     = 3                # how many cars may wait at the entrance
SPAWN_X       = FRONT_HOLD_X - (QUEUE_CAP + 1) * QUEUE_SPACING   # far-left spawn point
EXIT_X        =  20.0
GATE_CLEAR_MARGIN = 2.0          # an entering car past GATE_X + this no longer needs the gate

# -- gate ---------------------------------------------------------------------
GATE_OPEN_ANGLE = 78.0           # arm pitch when raised (deg)
GATE_SPEED      = 150.0          # deg/sec lift / lower
GATE_POST_Y     = -3.3           # post sits on the far side of the inbound lane
GATE_ARM_LEN    = 3.6            # arm reaches across the lane

# -- timing / motion ----------------------------------------------------------
DRIVE_SPEED    = 7.5             # units/sec along waypoints
SPAWN_INTERVAL = 1.0             # seconds between automatic arrivals
DWELL_MIN      = 26.0            # min seconds parked (>= fill time so FULL is reachable)
DWELL_MAX      = 46.0            # max seconds parked
MAX_VEHICLES   = TOTAL + QUEUE_CAP + 8   # safety cap on simultaneous live vehicles
SIM_STEP       = 1.0 / 30.0      # fixed simulation tick; frame remainder is preserved

# camera framing centre (content spans the entrance at SPAWN_X to the exit at EXIT_X)
VIEW_CX = (SPAWN_X + EXIT_X) / 2.0
