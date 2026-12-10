import cadquery as cq

# ---------------------------------------------------------------
# Wall-mounted low-profile doorstop ("blends in with the wall")
# Wall plane = X=0, room = +X, floor = Z=0
# ---------------------------------------------------------------
PLATE_T  = 8.0     # how far the back plate stands off the wall
PLATE_W  = 46.0    # width (along the baseboard)
PLATE_H  = 80.0    # height of the wall plate
PROJ     = 60.0    # overall projection into the room
WALL_TOP = 52.0    # wedge height where it meets the plate
NOSE_H   = 26.0    # blunt stop face height (higher than a door gap)
NOSE_W   = 34.0    # width of the blunt stop face
SCREW_Y  = 13.0
SCREW_Z  = 65.0

# ---- back plate -------------------------------------------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_T, PLATE_W, PLATE_H, centered=(False, True, False))
)
# soften the top so it reads as trim / a plinth cap
plate = plate.faces(">Z").edges().fillet(2.5)

# ---- countersunk wall fixings (2 x M4, entered from the room) ----
cutters = []
for sy in (-SCREW_Y, SCREW_Y):
    cutters.append(
        cq.Solid.makeCylinder(
            2.25, PLATE_T + 2.0,
            cq.Vector(PLATE_T + 1.0, sy, SCREW_Z),
            cq.Vector(-1, 0, 0),
        )
    )
    cutters.append(
        cq.Solid.makeCone(
            4.2, 2.25, 1.95,
            cq.Vector(PLATE_T, sy, SCREW_Z),
            cq.Vector(-1, 0, 0),
        )
    )
for c in cutters:
    plate = plate.cut(cq.Workplane(obj=c))

# ---- tapered wedge body -----------------------------------------
w_back = cq.Wire.makePolygon(
    [
        cq.Vector(PLATE_T, -PLATE_W / 2.0, 0.0),
        cq.Vector(PLATE_T,  PLATE_W / 2.0, 0.0),
        cq.Vector(PLATE_T,  PLATE_W / 2.0, WALL_TOP),
        cq.Vector(PLATE_T, -PLATE_W / 2.0, WALL_TOP),
    ],
    close=True,
)
w_nose = cq.Wire.makePolygon(
    [
        cq.Vector(PROJ, -NOSE_W / 2.0, 0.0),
        cq.Vector(PROJ,  NOSE_W / 2.0, 0.0),
        cq.Vector(PROJ,  NOSE_W / 2.0, NOSE_H),
        cq.Vector(PROJ, -NOSE_W / 2.0, NOSE_H),
    ],
    close=True,
)
wedge = cq.Solid.makeLoft([w_back, w_nose], ruled=True)
body = plate.union(cq.Workplane(obj=wedge))

# ---- soften the joint where the ramp springs out of the plate ----
try:
    sel = cq.selectors.BoxSelector((7.5, -25, 51.5), (8.5, 25, 52.5))
    body = body.edges(sel).fillet(3.0)
except Exception:
    pass

# ---- chamfer the two vertical edges of the blunt stop face ------
try:
    sel2 = cq.selectors.BoxSelector((59.5, -18, -1), (60.5, 18, 27))
    body = body.edges(sel2).chamfer(3.0)
except Exception:
    pass

result = body.clean()