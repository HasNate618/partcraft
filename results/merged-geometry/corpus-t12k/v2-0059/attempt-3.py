import cadquery as cq

# ---------------------------------------------------------------- parameters
W_PLATE = 84.0     # width of the wall plate
T_PLATE = 6.0      # plate thickness (stands off the wall)
H_PLATE = 76.0     # plate height
W_ARM = 78.0       # width of the cradle arm
ZF0, ZF1 = 10.0, 16.0  # floor slab bottom / top (6 mm slab)
YF = 68.0          # how far the cradle projects from the wall
LIP_H = 12.0       # how high the front lip stands above the floor
RAMP = 12.0        # 45 deg lead-in so the lip prints without support


def do_fillet(wp, radius, edges):
    """Fillet an explicit list of edges of the (single) solid on a workplane."""
    return cq.Workplane("XY").newObject([wp.val().fillet(radius, edges)])


# ---------------------------------------------------------------- wall plate
plate = cq.Workplane("XY").box(W_PLATE, T_PLATE, H_PLATE, centered=(True, False, False))
ys = plate.edges("|Y").vals()
plate = do_fillet(plate, 14.0, [e for e in ys if e.Center().z > 30.0])
plate = do_fillet(plate, 4.0, [e for e in plate.edges("|Y").vals()])

# ---------------------------------------------------------------- cradle arm
# side profile in the Y-Z plane: floor + 45 deg ramp + front lip
prof = [(0.0, ZF0), (YF, ZF0), (YF, ZF1 + LIP_H), (YF - RAMP, ZF1), (0.0, ZF1)]
arm = cq.Workplane("YZ").polyline(prof).close().extrude(W_ARM / 2.0, both=True)
arm = do_fillet(arm, 5.0, [e for e in arm.edges("|X").vals() if e.Center().y > 40.0])

body = plate.union(arm)

# soften the two re-entrant edges where the cradle meets the plate
cove = [e for e in body.edges("|X").vals()
        if abs(e.Center().y - T_PLATE) < 0.6
        and (abs(e.Center().z - ZF0) < 0.6 or abs(e.Center().z - ZF1) < 0.6)]
body = do_fillet(body, 4.0, cove)


# ---------------------------------------------------------------- cutters
def cut_it(wp, solid):
    return wp.cut(cq.Workplane("XY").newObject([solid]))


# two countersunk mounting holes (screw heads sit flush)
for z in (64.0, 32.0):
    shank = cq.Solid.makeCylinder(2.3, T_PLATE + 2.0,
                                  cq.Vector(0.0, -1.0, z), cq.Vector(0, 1, 0))
    cbore = cq.Solid.makeCylinder(4.5, 3.2,
                                  cq.Vector(0.0, T_PLATE - 3.2, z), cq.Vector(0, 1, 0))
    body = cut_it(body, shank)
    body = cut_it(body, cbore)

# three drain slots straight through the floor
for x in (-24.0, 0.0, 24.0):
    body = cut_it(body, cq.Solid.makeBox(10.0, 34.0, 20.0, cq.Vector(x - 5.0, 17.0, 2.0)))

result = body.clean()