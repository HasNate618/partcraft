import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, T = 25.0, 70.0, 4.0     # back plate, 4 mm section
REACH, HOOK_W, FORK_H = 30.0, 20.0, 15.0  # hook projection, hook width, fork height
DRAIN = 8.0                                # drainage gap
KH_HOLE_D, KH_SLOT_W, KH_SLOT_L, KH_SPAN = 6.0, 3.0, 8.0, 45.0

# ---------------- back plate ----------------
plate = cq.Workplane("XY").box(PLATE_W, T, PLATE_H, centered=(True, False, False))
plate = plate.edges("|Z").fillet(1.5)

# ---------------- keyhole slots (through the plate, 45 mm apart) ----------------
def keyhole(zc):
    hole = cq.Workplane("XZ").center(0, zc).circle(KH_HOLE_D / 2.0).extrude(10, both=True)
    slot = (cq.Workplane("XZ").center(0, zc - KH_SLOT_L / 2.0)
            .rect(KH_SLOT_W, KH_SLOT_L).extrude(10, both=True))
    return hole.union(slot)

for zc in (37.5 + KH_SPAN / 2.0, 37.5 - KH_SPAN / 2.0):
    plate = plate.cut(keyhole(zc))

# ---------------- hook: J profile in the YZ plane, extruded across X ----------------
# (Y,Z) profile: arm 30 mm forward of the plate face, 15 mm upturned fork at the tip
prof = [(0.0, 0.0),
        (T + REACH, 0.0),
        (T + REACH, T + FORK_H),
        (T + REACH - T, T + FORK_H),
        (T + REACH - T, T),
        (0.0, T)]
hook = cq.Workplane("YZ").polyline(prof).close().extrude(HOOK_W / 2.0, both=True)
hook = hook.edges(cq.selectors.NearestToPointSelector((0, T + REACH - T, T))).fillet(2.5)

result = plate.union(hook)

# ---------------- 8 mm drainage gap through the hook deck ----------------
drain = cq.Workplane("XY").box(DRAIN, 18.0, 6.0, centered=(True, False, False)).translate((0, 8.0, -1.0))
result = result.cut(drain)