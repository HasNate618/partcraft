import cadquery as cq

# ------------------------------------------------------------------
# Screw-down desk cable grommet (one-piece split-clamp design)
# - Flange sits on the desk surface, sleeve drops into a 60 mm desk hole
# - A split slot + two clamp ears let an M4 screw squeeze the sleeve
#   and grip all the cables passing through the single hole
# Dimensions in mm, chosen for a typical 18-25 mm thick desktop.
# ------------------------------------------------------------------

flange_r   = 41.0    # flange outer radius (82 mm OD)
flange_t   = 4.0     # flange thickness
bore_r     = 22.0    # cable passage bore (44 mm dia)
sleeve_r   = 29.6    # sleeve outer radius -> 59.2 mm, fits a 60 mm hole
sleeve_len = 20.0    # sleeve length below/through the desk
sleeve_top = flange_t + sleeve_len

slot_w     = 3.2     # clamp slot width
ear_len    = 12.0    # ear radial length
ear_w      = 8.0     # ear tangential thickness
ear_h      = 12.0    # ear height above flange top
ear_cx     = 31.0    # ear/screw centre radius
screw_d    = 4.5     # M4 clearance hole
screw_z    = flange_t + ear_h / 2.0   # screw axis height

# --- flange (rounded top edge, small bottom chamfer) ---
flange = (
    cq.Workplane("XY")
    .circle(flange_r)
    .extrude(flange_t)
    .edges(">Z").fillet(1.5)
    .edges("<Z").chamfer(0.6)
)

# --- sleeve with lead-in chamfer at its free end ---
sleeve = (
    cq.Workplane("XY")
    .circle(sleeve_r)
    .extrude(sleeve_top)
    .edges(">Z").chamfer(1.5)
)

body = flange.union(sleeve)

# --- clamp ears (vertical edges rounded) ---
for s in (1, -1):
    ear = (
        cq.Workplane("XY")
        .box(ear_len, ear_w, ear_h, centered=(True, True, False))
        .edges("|Z").fillet(2.0)
        .translate((ear_cx, s * (slot_w / 2.0 + ear_w / 2.0), flange_t))
    )
    body = body.union(ear)

# --- M4 screw clearance hole through both ears (axis along Y) ---
screw_hole = (
    cq.Workplane("XY").circle(screw_d / 2.0).extrude(26.0)
    .rotate((0, 0, 0), (1, 0, 0), 90)
    .translate((ear_cx, 13.0, screw_z))
)
body = body.cut(screw_hole)

# --- hex nut trap on the -Y ear outer face (7.2 mm A/F, 3.5 deep) ---
nut = (
    cq.Workplane("XY").polygon(6, 8.32).extrude(4.5)
    .rotate((0, 0, 0), (1, 0, 0), 90)
    .translate((ear_cx, -6.0, screw_z))
)
body = body.cut(nut)

# --- screw-head counterbore on the +Y ear outer face ---
cbore = (
    cq.Workplane("XY").circle(4.4).extrude(2.5)
    .rotate((0, 0, 0), (1, 0, 0), 90)
    .translate((ear_cx, 9.5, screw_z))
)
body = body.cut(cbore)

# --- clamp slot: splits flange, sleeve and separates the ears ---
slot = (
    cq.Workplane("XY")
    .box(32.0, slot_w, sleeve_top + 4.0, centered=(False, True, False))
    .translate((17.0, 0, -1.0))
)
body = body.cut(slot)

# --- cable bore through everything ---
bore = (
    cq.Workplane("XY").circle(bore_r).extrude(sleeve_top + 2.0)
    .translate((0, 0, -1.0))
)
body = body.cut(bore)

# --- chamfer the top inner edge so cables feed in easily ---
result = body.faces(">Z").edges(cq.selectors.RadiusNthSelector(0)).chamfer(1.0)