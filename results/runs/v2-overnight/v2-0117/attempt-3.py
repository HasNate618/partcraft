import cadquery as cq

# ------------------------------------------------------------------
# Weatherproof-ish door-sensor enclosure with magnet-tab slot.
# Single printed piece: base + hinged lid (thin living-hinge web at
# the back), lid shown closed. All dimensions in mm.
#
# Assumed sensor body ~40 x 40 x 12 mm -> cavity 45 x 41 x 19 mm.
# Magnet tab ~10 mm wide, ~3 mm thick -> slot 13 x 3.5 mm obround.
# ------------------------------------------------------------------

W, D, H = 50.0, 46.0, 21.5          # base outer footprint and rim height
WALL = 2.5                          # side wall thickness
FLOOR = 2.5                         # floor thickness
R_OUT = 4.0                         # outer corner radius
CAV_W, CAV_D = W - 2*WALL, D - 2*WALL   # 45 x 41 cavity
R_CAV = 2.5

# ---- base shell -------------------------------------------------
base = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z").fillet(R_OUT)
)
cavity = (
    cq.Workplane("XY").workplane(offset=FLOOR)
    .box(CAV_W, CAV_D, H, centered=(True, True, False))
    .edges("|Z").fillet(R_CAV)
)
base = base.cut(cavity)

# ---- shallow gasket groove in the rim (weatherproof-ish) --------
groove = (
    cq.Workplane("XY").workplane(offset=H - 0.8)
    .rect(W - 1.6, D - 1.6).extrude(0.8)
    .cut(
        cq.Workplane("XY").workplane(offset=H - 0.9)
        .rect(W - 3.4, D - 3.4).extrude(1.0)
    )
)
base = base.cut(groove)

# ---- magnet-tab slot through the front wall (y = -D/2) ----------
# obround 13 wide x 3.5 tall, centred at z = 12 (sensor tab height)
slot_cutter = (
    cq.Workplane("XZ", origin=(0, -D/2 + 4.0, 12.0))
    .slot2D(13.0, 3.5, 0)
    .extrude(8.0)
)
base = base.cut(slot_cutter)

# ---- lid: 1 mm overhang all round for a shingling drip edge -----
LID_T = 2.5
GAP = 0.4                            # small gap lid underside -> rim
lid_z = H + GAP                      # lid underside at 21.9
lid = (
    cq.Workplane("XY").workplane(offset=lid_z)
    .box(W + 2.0, D + 2.0, LID_T, centered=(True, True, False))
    .edges("|Z").fillet(R_OUT + 1.0)
)

# ---- plug lip that drops into the cavity (0.3 mm clearance) -----
lip_o_w, lip_o_d = CAV_W - 0.6, CAV_D - 0.6     # 44.4 x 40.4
lip_t = 1.5
lip = (
    cq.Workplane("XY").workplane(offset=lid_z - 3.0)
    .box(lip_o_w, lip_o_d, 3.0, centered=(True, True, False))
    .edges("|Z").fillet(R_CAV - 0.3)
    .cut(
        cq.Workplane("XY").workplane(offset=lid_z - 3.1)
        .box(lip_o_w - 2*lip_t, lip_o_d - 2*lip_t, 3.2,
             centered=(True, True, False))
        .edges("|Z").fillet(R_CAV - 0.3 - lip_t)
    )
)

# ---- living hinge web at the back edge (0.8 thick, 20 wide) -----
hinge = (
    cq.Workplane("XY").workplane(offset=H - 0.5)
    .box(20.0, WALL, 1.0 + GAP, centered=(True, False, False))
    .translate((0, D/2 - WALL, 0))
)

result = base.union(hinge).union(lip).union(lid)

print(result.val().isValid())
print(result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)