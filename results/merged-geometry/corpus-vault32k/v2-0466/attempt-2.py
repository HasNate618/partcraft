import cadquery as cq

# DIAGNOSTIC A: 260 wide, modelled in the recommended PRINT orientation
# (top plate on the bed, side/back panels rising) - same solid, flipped in Z.
W, D, H = 260.0, 180.0, 60.0
T_TOP, T_SIDE, T_BACK = 6.0, 8.0, 5.0
F = 3.0
SLOT_W, SLOT_L, PITCH = 20.0, 110.0, 30.0
N_SLOTS = 8
SLOT_Y0 = 25.0
NOTCH_W, NOTCH_D = 40.0, 25.0

def blk(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))

side_l = blk(0.0, T_SIDE, 0.0, D, 0.0, H)
side_r = blk(W - T_SIDE, W, 0.0, D, 0.0, H)
back   = blk(0.0, W, D - T_BACK, D, 0.0, H)
plate  = blk(0.0, W, 0.0, D, 0.0, T_TOP)

stand = side_l.union(side_r).union(back).union(plate)
zt = T_TOP

def is_internal(e):
    c = e.Center()
    at_side = abs(c.x - T_SIDE) < 0.5 or abs(c.x - (W - T_SIDE)) < 0.5
    at_back = abs(c.y - (D - T_BACK)) < 0.5
    if abs(c.z - zt) < 0.5 and (at_side or at_back):
        return True
    if at_side and at_back and c.z > zt + 1.0:
        return True
    return False

stand = stand.edges().filter(is_internal).fillet(F)

def is_outer_corner(e):
    c = e.Center()
    return ((abs(c.x) < 0.5 or abs(c.x - W) < 0.5) and
            (abs(c.y) < 0.5 or abs(c.y - D) < 0.5))

stand = stand.edges("|Z").filter(is_outer_corner).fillet(F)

centers = [(W / 2 + (i - (N_SLOTS - 1) / 2.0) * PITCH, SLOT_Y0 + SLOT_L / 2.0)
           for i in range(N_SLOTS)]
slot_cut = (cq.Workplane("XY", origin=(0, 0, -1.0)).pushPoints(centers)
            .rect(SLOT_W, SLOT_L).extrude(T_TOP + 2.0))
notch_cut = (cq.Workplane("XY", origin=(0, 0, -1.0))
             .pushPoints([(W / 2, D - NOTCH_D / 2.0)])
             .rect(NOTCH_W, NOTCH_D).extrude(T_TOP + 2.0))

stand = stand.cut(slot_cut).cut(notch_cut)
result = stand