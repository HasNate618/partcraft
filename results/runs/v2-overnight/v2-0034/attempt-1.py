import cadquery as cq
import math

# Angled drawing stand for a 13-inch tablet
# Back plate 320 x 240 x 8 mm tilted 68 deg from the desk,
# side rails 18 mm tall trapping the tablet edges,
# front pen ledge 300 x 40 mm with 12 mm lip and two 9 mm stylus wells,
# folding rear legs 180 mm long with three detent notches each.

PLATE_W, PLATE_H, PLATE_T = 320.0, 240.0, 8.0
TILT = 68.0
RAIL_W, RAIL_H, RAIL_Y0 = 12.0, 18.0, 16.0
LEDGE_L, LEDGE_D, LEDGE_T = 300.0, 40.0, 14.0
LIP_H, LIP_T = 12.0, 6.0
WELL_D, WELL_DEPTH, WELL_X, WELL_Y = 9.0, 10.0, 100.0, -20.0
LEG_L, LEG_W, LEG_T = 180.0, 20.0, 10.0
HINGE_Y, LEG_X = 150.0, 110.0          # hinge height along plate, leg spacing
NOTCH_R = 3.5
NOTCH_YS = (70.0, 95.0, 120.0)         # detent notch positions along leg
LUG_R = 6.0

def box_at(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))

# --- back plate + side rails, built flat then tilted 68 deg about X ---
plate = box_at(-PLATE_W / 2, 0, 0, PLATE_W, PLATE_H, PLATE_T)
plate = plate.union(box_at(-PLATE_W / 2, RAIL_Y0, PLATE_T, RAIL_W, PLATE_H - RAIL_Y0, RAIL_H))
plate = plate.union(box_at(PLATE_W / 2 - RAIL_W, RAIL_Y0, PLATE_T, RAIL_W, PLATE_H - RAIL_Y0, RAIL_H))
plate = plate.rotate((0, 0, 0), (1, 0, 0), TILT)

# --- front pen ledge, horizontal on the desk, with front lip ---
ledge = box_at(-LEDGE_L / 2, -LEDGE_D, 0, LEDGE_L, LEDGE_D, LEDGE_T)
lip = box_at(-LEDGE_L / 2, -LEDGE_D, LEDGE_T, LEDGE_L, LIP_T, LIP_H)

# --- rear legs: hinge on plate back, foot on desk, three detent notches ---
hy = HINGE_Y * math.cos(math.radians(TILT))
hz = HINGE_Y * math.sin(math.radians(TILT))
beta = -math.degrees(math.asin(hz / LEG_L))   # leg tilt so foot lands on desk

def make_leg(xc):
    leg = box_at(-LEG_W / 2, 0, 0, LEG_W, LEG_L, LEG_T)
    for ny in NOTCH_YS:
        notch = cq.Solid.makeCylinder(NOTCH_R, LEG_W + 4,
                                      cq.Vector(-LEG_W / 2 - 2, ny, 0),
                                      cq.Vector(1, 0, 0))
        leg = leg.cut(notch)
    return leg.rotate((0, 0, 0), (1, 0, 0), beta).translate((xc, hy, hz))

leg_l = make_leg(-LEG_X)
leg_r = make_leg(LEG_X)

# --- hinge lugs tying each leg to the plate back (folding pivot pins) ---
lug_len = LEG_W + 4
lug_l = cq.Solid.makeCylinder(LUG_R, lug_len, cq.Vector(-LEG_X - lug_len / 2, hy, hz), cq.Vector(1, 0, 0))
lug_r = cq.Solid.makeCylinder(LUG_R, lug_len, cq.Vector(LEG_X - lug_len / 2, hy, hz), cq.Vector(1, 0, 0))

# --- assemble ---
result = plate.union(ledge).union(lip).union(leg_l).union(leg_r)
result = result.union(cq.Workplane("XY").newObject([lug_l]))
result = result.union(cq.Workplane("XY").newObject([lug_r]))

# --- two 9 mm stylus wells, blind pockets in the ledge top ---
for wx in (-WELL_X, WELL_X):
    well = cq.Solid.makeCylinder(WELL_D / 2, WELL_DEPTH + 1,
                                 cq.Vector(wx, WELL_Y, LEDGE_T - WELL_DEPTH),
                                 cq.Vector(0, 0, 1))
    result = result.cut(well)

print("valid:", result.val().isValid())
print("solids:", len(result.val().Solids()))