"""LotWatch - procedural building blocks plus camera and lighting setup.

Every visible object is built from these helpers: solid-coloured boxes and flat
cards, plus a hollow rectangle (four thin cards) for painted bay outlines. No
external models, textures, audio or fonts are loaded; models/box is a Panda
built-in unit cube. Panda3D is Z-up: a default CardMaker card stands vertical
facing -Y, so it is pitched -90 to lie flat on the ground as paint, with the card
frame mapping (left, right, bottom, top) to (xmin, xmax, ymin, ymax).
"""

from panda3d.core import (
    AmbientLight, DirectionalLight, CardMaker, TransparencyAttrib, Vec4,
)

import theme


def make_box(parent, name, size, pos, color, hpr=(0, 0, 0)):
    """A box of full dimensions `size` centred at `pos` (under a holder node)."""
    sx, sy, sz = size
    holder = parent.attachNewNode(name)
    holder.setPos(pos[0], pos[1], pos[2])
    holder.setHpr(hpr[0], hpr[1], hpr[2])

    box = loader.loadModel("models/box")  # noqa: F821 (Panda builtin)
    box.reparentTo(holder)
    box.setScale(sx, sy, sz)
    box.setPos(-sx / 2.0, -sy / 2.0, -sz / 2.0)
    box.setTextureOff(1)
    box.setColor(color[0], color[1], color[2], color[3])
    if color[3] < 1.0:
        box.setTransparency(TransparencyAttrib.MAlpha)
    return holder


def make_card(parent, name, frame, pos, color, hpr=(0, -90, 0)):
    """A flat two-sided coloured card. Default hpr lays it flat on the ground."""
    maker = CardMaker(name)
    maker.setFrame(frame[0], frame[1], frame[2], frame[3])

    card = parent.attachNewNode(maker.generate())
    card.setPos(pos[0], pos[1], pos[2])
    card.setHpr(hpr[0], hpr[1], hpr[2])
    card.setColor(color[0], color[1], color[2], color[3])
    if color[3] < 1.0:
        card.setTransparency(TransparencyAttrib.MAlpha)
    card.setTwoSided(True)
    return card


def make_outline(parent, name, half_w, half_l, pos, color, thickness=0.12):
    """A hollow rectangle of four thin flat cards (a painted bay boundary).

    half_w / half_l are the half-extents in X / Y; the rectangle is centred at
    `pos` and lies flat on the ground.
    """
    root = parent.attachNewNode(name)
    root.setPos(pos[0], pos[1], pos[2])
    t = thickness
    sides = [
        ("x_neg", (-half_w, -half_w + t, -half_l, half_l)),
        ("x_pos", (half_w - t, half_w, -half_l, half_l)),
        ("y_neg", (-half_w, half_w, -half_l, -half_l + t)),
        ("y_pos", (-half_w, half_w, half_l - t, half_l)),
    ]
    for sname, fr in sides:
        c = make_card(root, sname, frame=fr, pos=(0, 0, 0), color=color)
        c.setLightOff()
    return root


def setup_camera(app):
    """A fixed elevated three-quarter view that frames the whole facility."""
    app.disableMouse()
    app.camera.setPos(theme.VIEW_CX, -30.0, 34.0)
    app.camera.lookAt(theme.VIEW_CX, 2.0, 0.0)
    app.camLens.setFov(62)
    app.camLens.setNear(0.5)
    app.camLens.setFar(400)


def setup_lighting(root):
    """Bright even ambient (keeps the flat colours readable) plus one soft
    directional light for a hint of shading on the cars and the gate."""
    ambient = AmbientLight("lot_ambient")
    ambient.setColor(Vec4(0.66, 0.67, 0.71, 1))
    root.setLight(root.attachNewNode(ambient))

    sun = DirectionalLight("lot_sun")
    sun.setColor(Vec4(0.52, 0.52, 0.55, 1))
    sun_np = root.attachNewNode(sun)
    sun_np.setHpr(-40, -60, 0)
    root.setLight(sun_np)
