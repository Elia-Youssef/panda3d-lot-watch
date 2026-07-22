"""LotWatch - the on-screen occupancy dashboard.

A persistent panel on aspect2d showing the five required metrics (total,
occupied, available, occupancy percentage and facility status), an occupancy
bar, a colour legend and a Reset button. It is built once with mayChange labels;
update_metrics only mutates text, colours and the bar value, so it never leaks or
rebuilds. The panel is anchored to a2dTopLeft so it remains visible across window
aspect-ratio changes without covering the lot centre.
"""

from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectGui import DirectButton, DirectFrame, DirectWaitBar
from direct.gui import DirectGuiGlobals as DGG
from panda3d.core import TextNode

import theme

ALEFT = TextNode.ALeft
ACENTER = TextNode.ACenter
ARIGHT = TextNode.ARight

PX = 0.50            # panel centre x from a2dTopLeft
LABEL_X = 0.08       # left-aligned metric labels
VALUE_X = 0.94       # right-aligned metric values


class Dashboard:
    def __init__(self, app):
        self.app = app
        o = app.a2dTopLeft.attachNewNode("dashboard")
        self.root = o

        # panel background + accent border
        DirectFrame(parent=o, pos=(PX, 0, -0.45), frameColor=theme.PANEL_FILL,
                    frameSize=(-0.50, 0.50, -0.45, 0.42))
        DirectFrame(parent=o, pos=(PX, 0, -0.45), frameColor=theme.PANEL_BORDER,
                    frameSize=(-0.50, 0.50, 0.40, 0.42))

        OnscreenText(text="PARKING FACILITY OVERVIEW", parent=o, pos=(PX, -0.125),
                     scale=0.045, fg=theme.PANEL_BORDER, align=ACENTER,
                     mayChange=False)

        self.total_val = self._row(o, "Total Spaces", -0.23, theme.TEXT_MAIN)
        self.occ_val = self._row(o, "Occupied Spaces", -0.31, theme.STATUS_FULL)
        self.avail_val = self._row(o, "Available Spaces", -0.39, theme.STATUS_OK)
        self.pct_val = self._row(o, "Occupancy", -0.47, theme.TEXT_MAIN)

        # occupancy bar
        self.bar = DirectWaitBar(parent=o, range=100, value=0, pos=(PX, 0, -0.54),
                                 frameSize=(-0.40, 0.40, -0.025, 0.025),
                                 frameColor=(0.05, 0.06, 0.09, 1.0),
                                 barColor=theme.STATUS_OK)

        # facility status (label + big value)
        OnscreenText(text="Facility Status", parent=o, pos=(LABEL_X, -0.63),
                     scale=0.05, fg=theme.TEXT_LABEL, align=ALEFT, mayChange=False)
        self.status_val = OnscreenText(text="AVAILABLE", parent=o, pos=(VALUE_X, -0.635),
                                       scale=0.058, fg=theme.STATUS_OK, align=ARIGHT,
                                       mayChange=True)

        # legend
        DirectFrame(parent=o, pos=(0.10, 0, -0.725), frameColor=theme.SPACE_FREE,
                    frameSize=(-0.028, 0.028, -0.022, 0.022))
        OnscreenText(text="Available", parent=o, pos=(0.16, -0.738), scale=0.04,
                     fg=theme.TEXT_MAIN, align=ALEFT, mayChange=False)
        DirectFrame(parent=o, pos=(0.62, 0, -0.725), frameColor=theme.SPACE_OCCUPIED,
                    frameSize=(-0.028, 0.028, -0.022, 0.022))
        OnscreenText(text="Occupied", parent=o, pos=(0.68, -0.738), scale=0.04,
                     fg=theme.TEXT_MAIN, align=ALEFT, mayChange=False)

        # reset button
        self.reset_btn = DirectButton(
            text="RESET  (R)", parent=o, pos=(PX, 0, -0.84), scale=0.05,
            frameColor=theme.PANEL_BORDER, text_fg=(0.02, 0.05, 0.10, 1),
            relief=DGG.RIDGE, frameSize=(-3.4, 3.4, -0.7, 0.9),
            command=self.app.reset)

        # standing caption (bottom of screen, clear of the lot)
        OnscreenText(
            text="Continuous parking-occupancy monitor.  Press R or click RESET to restart.",
            parent=app.a2dBottomCenter, pos=(0, 0.07), scale=0.042, fg=theme.TEXT_DIM,
            align=ACENTER, mayChange=False)

    def _row(self, o, label, z, value_color):
        OnscreenText(text=label, parent=o, pos=(LABEL_X, z), scale=0.046,
                     fg=theme.TEXT_LABEL, align=ALEFT, mayChange=False)
        return OnscreenText(text="0", parent=o, pos=(VALUE_X, z - 0.004), scale=0.05,
                            fg=value_color, align=ARIGHT, mayChange=True)

    def update_metrics(self, total, occupied, available, pct, status):
        self.total_val.setText("%d" % total)
        self.occ_val.setText("%d" % occupied)
        self.avail_val.setText("%d" % available)
        self.pct_val.setText("%d%%" % int(round(pct)))
        self.bar["value"] = pct
        if status == "FULL":
            self.bar["barColor"] = theme.STATUS_FULL
            self.status_val.setText("FULL")
            self.status_val["fg"] = theme.STATUS_FULL
        else:
            self.bar["barColor"] = theme.STATUS_OK
            self.status_val.setText("AVAILABLE")
            self.status_val["fg"] = theme.STATUS_OK
