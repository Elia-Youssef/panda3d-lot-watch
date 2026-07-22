"""LotWatch - the entrance barrier.

A post beside the inbound lane carries a striped arm that pitches up to admit a
car and back down behind it. The gate is driven by demand: set_demand(n) is
called each frame with how many arriving cars currently need it up; the arm eases
toward the open angle when n > 0 and toward closed when n == 0, so it visibly
lifts as a car arrives and lowers once the entrance is clear. No intervals are
used: the angle is advanced arithmetically in update(dt), so it is frame-rate
independent, single-steppable in tests, and trivially reset.
"""

import theme
from geometry import make_box


class Gate:
    def __init__(self, parent):
        self.root = parent.attachNewNode("gate")

        # post on the far side of the inbound lane
        make_box(self.root, "gate_post", size=(0.5, 0.5, 2.0),
                 pos=(theme.GATE_X, theme.GATE_POST_Y, 1.0), color=theme.GATE_POST)

        # pivot at the top of the post; the arm swings about the post's X axis
        self.pivot = self.root.attachNewNode("gate_pivot")
        self.pivot.setPos(theme.GATE_X, theme.GATE_POST_Y, 1.75)
        self._build_arm()

        self.angle = 0.0        # current pitch; 0 = down / blocking
        self.target = 0.0

    def _build_arm(self):
        # striped arm built from segments, pointing +Y across the lane
        seg = theme.GATE_ARM_LEN / 6.0
        for i in range(6):
            color = theme.GATE_ARM_A if i % 2 == 0 else theme.GATE_ARM_B
            box = make_box(self.pivot, "arm_seg_%d" % i,
                           size=(0.18, seg * 0.94, 0.22),
                           pos=(0, seg * (i + 0.5), 0), color=color)
            box.setLightOff()

    def set_demand(self, n):
        """n = number of arriving cars that currently need the gate open."""
        self.target = theme.GATE_OPEN_ANGLE if n > 0 else 0.0

    @property
    def is_open(self):
        return self.angle >= theme.GATE_OPEN_ANGLE - 1.0

    def update(self, dt):
        step = theme.GATE_SPEED * dt
        if self.angle < self.target:
            self.angle = min(self.target, self.angle + step)
        elif self.angle > self.target:
            self.angle = max(self.target, self.angle - step)
        self.pivot.setP(self.angle)

    def reset(self):
        self.angle = 0.0
        self.target = 0.0
        self.pivot.setP(0.0)
