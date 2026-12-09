import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H   = 600.0, 260.0, 130.0     # overall envelope
PLATE_T   = 8.0                     # top plate thickness
LEG       = 40.0                    # leg square section
WALL      = 8.0                     # leg wall thickness
RAIL_H    = 20.0                    # cross-brace rail height
RAIL_T    = 20.0                    # cross-brace rail thickness
HOLE_D    = 60.0                    # cable hole diameter
HOLE_OFF  = 60.0                    # cable hole centre distance from rear edge
FILLET    = 4.0

hw, hd   = W / 2.0, D / 2.0
leg_cx   = hw - LEG / 2.0
leg_cy   = hd - LEG / 2.0
leg_c    = [(-leg_cx, -leg_cy), (leg_cx, -leg_cy),
            (-leg_cx,  leg_cy), (leg_cx,  leg_cy)]

# ---------------- top plate ----------------
plate = (cq.Workplane("XY")
         .box(W, D, PLATE_T, centered=(True, True, False))
         .translate((0, 0, H - PLATE_T)))

# ---------------- four hollow legs (open at the bottom) ----------------
legs = cq.Workplane("XY").pushPoints(leg_c).rect(LEG, LEG).extrude(H)

cavity = (cq.Workplane("XY").pushPoints(leg_c)
          .rect(LEG - 2 * WALL, LEG - 2 * WALL).extrude(H - PLATE_T))

# ---------------- front & rear cross-brace rails (under the plate) ----------------
rail_z   = H - PLATE_T - RAIL_H
front_rail = (cq.Workplane("XY")
              .box(W, RAIL_T, RAIL_H, centered=(True, True, False))
              .translate((0, -(hd - RAIL_T / 2), rail_z)))
rear_rail  = (cq.Workplane("XY")
              .box(W, RAIL_T, RAIL_H, centered=(True, True, False))
              .translate((0,  (hd - RAIL_T / 2), rail_z)))

part = plate.union(legs).union(front_rail).union(rear_rail)
part = part.cut(cavity)

# ---------------- 60 mm cable hole at rear centre ----------------
hole_y = hd - HOLE_OFF
hole = (cq.Workplane("XY").center(0, hole_y)
        .circle(HOLE_D / 2).extrude(H))
part = part.cut(hole)

# ---------------- 4 mm fillets ----------------
# outer vertical corner columns (full height) + top perimeter + cable hole rim
def pick(e):
    c = e.Center()
    if abs(c.z - H) < 1e-3:                                    # everything on the top face
        return True
    if (abs(abs(c.x) - hw) < 1e-3) and (abs(abs(c.y) - hd) < 1e-3):
        return True                                            # outer vertical corners
    return False

sel = part.edges().filter(pick)
part = part.fillet(FILLET, sel)

result = part