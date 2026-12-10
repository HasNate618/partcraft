import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 260.0, 180.0, 60.0            # overall width (X) / depth (Y) / height (Z)
T_TOP, T_SIDE, T_BACK = 6.0, 8.0, 5.0   # top plate / side panel / back panel thickness
F = 3.0                                  # fillet radius

SLOT_W, SLOT_L, PITCH = 20.0, 110.0, 30.0   # ventilation slots (width, length, pitch)
N_SLOTS = 8
SLOT_Y0 = 25.0                               # front end of slot pattern

NOTCH_W, NOTCH_D = 40.0, 25.0                # rear cable notch (width, depth)


def blk(x0, x1, y0, y1, z0, z1):
    """Axis aligned block with its corner at (x0, y0, z0)."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


# ---------------- one piece frame ----------------
side_l = blk(0.0, T_SIDE, 0.0, D, 0.0, H)             # left solid side panel
side_r = blk(W - T_SIDE, W, 0.0, D, 0.0, H)           # right solid side panel
back   = blk(0.0, W, D - T_BACK, D, 0.0, H)           # 5 mm back panel
top    = blk(0.0, W, 0.0, D, H - T_TOP, H)            # 6 mm top plate

stand = side_l.union(side_r).union(back).union(top)

zc = H - T_TOP          # underside of the top plate


# ---------------- 3 mm internal (concave) fillets ----------------
def is_internal(e):
    c = e.Center()
    at_side = abs(c.x - T_SIDE) < 0.5 or abs(c.x - (W - T_SIDE)) < 0.5
    at_back = abs(c.y - (D - T_BACK)) < 0.5
    if abs(c.z - zc) < 0.5 and (at_side or at_back):     # plate -> side / back
        return True
    if at_side and at_back and c.z < zc - 1.0:           # side -> back
        return True
    return False


stand = stand.edges().filter(is_internal).fillet(F)


# ---------------- 3 mm rounds on the four outer vertical corners ----------------
def is_outer_corner(e):
    c = e.Center()
    return ((abs(c.x) < 0.5 or abs(c.x - W) < 0.5) and
            (abs(c.y) < 0.5 or abs(c.y - D) < 0.5))


stand = stand.edges("|Z").filter(is_outer_corner).fillet(F)


# ---------------- ventilation slots + rear cable notch ----------------
centers = [(W / 2 + (i - (N_SLOTS - 1) / 2.0) * PITCH, SLOT_Y0 + SLOT_L / 2.0)
           for i in range(N_SLOTS)]

slot_cut = (cq.Workplane("XY", origin=(0, 0, zc - 1.0))
            .pushPoints(centers)
            .rect(SLOT_W, SLOT_L)
            .extrude(T_TOP + 2.0))

notch_cut = (cq.Workplane("XY", origin=(0, 0, zc - 1.0))
             .pushPoints([(W / 2, D - NOTCH_D / 2.0)])
             .rect(NOTCH_W, NOTCH_D)
             .extrude(T_TOP + 2.0))

stand = stand.cut(slot_cut).cut(notch_cut)

result = stand