import cadquery as cq

# ---- parameters (mm) ----
L      = 50.0   # length along the desk edge   (Y)
D      = 25.0   # depth from spine to open end (X)
t      = 3.0    # body wall thickness
GAP    = 22.0   # jaw gap (desk is 20 mm)
H      = t + GAP + t          # 28 mm overall body height
LIP_H  = 6.0    # cable channel depth  -> raised lips on the upper face
CH_W   = 8.0    # cable channel width
CH_X0  = 10.0   # channel from X=10 to X=18
RIB_H  = 1.0    # grip rib height
RIB_W  = 3.0    # grip rib width
RIB_X0 = 17.0   # rib from X=17 to X=20


def blk(x0, x1, y0, y1, z0, z1):
    """Axis aligned box from corner (x0,y0,z0) to (x1,y1,z1)."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(False, False, False))
            .translate((x0, y0, z0)))


# ---- U-shaped body: bottom arm + spine + top arm ----
bottom_arm = blk(0, D, 0, L, 0, t)
spine      = blk(0, t, 0, L, 0, H)
top_arm    = blk(0, D, 0, L, H - t, H)

body = bottom_arm.union(spine).union(top_arm).clean()

# soften the two inside jaw corners (r = 2)
inner = body.edges("|Y").filter(
    lambda e: abs(e.Center().x - t) < 1e-6 and
              (abs(e.Center().z - t) < 1e-6 or abs(e.Center().z - (H - t)) < 1e-6))
body = body.newObject(inner).fillet(2.0)

# ---- raised lips forming the 8 x 6 cable channel on the upper face ----
lip1 = blk(CH_X0 - t, CH_X0, 0, L, H, H + LIP_H)
lip2 = blk(CH_X0 + CH_W, CH_X0 + CH_W + t, 0, L, H, H + LIP_H)
result = body.union(lip1).union(lip2).clean()

# ---- two 3 mm grip ribs inside the jaw (effective gap 20 mm) ----
rib_low = blk(RIB_X0, RIB_X0 + RIB_W, 0, L, t, t + RIB_H)
rib_up  = blk(RIB_X0, RIB_X0 + RIB_W, 0, L, H - t - RIB_H, H - t)
result = result.union(rib_low).union(rib_up).clean()

# ---- finishing: round the lip tops, the spine outer edges and flare the mouth ----
lip_tops = result.edges("|Y").filter(
    lambda e: abs(e.Center().z - (H + LIP_H)) < 1e-6)
result = result.newObject(lip_tops).fillet(1.0)

spine_out = result.edges("|Y").filter(
    lambda e: abs(e.Center().x) < 1e-6 and
              (abs(e.Center().z) < 1e-6 or abs(e.Center().z - H) < 1e-6))
result = result.newObject(spine_out).fillet(1.5)

mouth = result.edges("|Y").filter(
    lambda e: abs(e.Center().x - D) < 1e-6 and
              (abs(e.Center().z - t) < 1e-6 or abs(e.Center().z - (H - t)) < 1e-6))
result = result.newObject(mouth).chamfer(1.5)

result = result.clean().val()