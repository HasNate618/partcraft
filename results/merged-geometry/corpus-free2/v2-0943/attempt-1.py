import cadquery as cq

# ---------------- parameters (mm) ----------------
PIPE_OD  = 30.0          # pipe outside diameter the clamp grips
CLEAR    = 0.4           # diametral clearance on the bore
R_IN     = PIPE_OD/2 + CLEAR/2      # 15.2
R_OUT    = 20.0                     # collar outside radius
H        = 26.0                     # collar height (pipe axis = Z)

SLIT_W   = 3.0           # clamping slit width
TAB_T    = 9.5           # tab thickness (Y)
TAB_L    = 16.0          # tab length (X)
TAB_H    = 18.0          # tab height (Z)
BOLT_R   = 2.2           # M4 clearance radius
BOLT_X   = 25.0          # bolt axis position

PLATE_X0 = -25.0         # outer (motor) face of the mounting plate
PLATE_T  = 8.0           # plate thickness (X)
PLATE_W  = 36.0          # plate width (Y)
PLATE_H  = 36.0          # plate height (Z)

# ---------------- collar ----------------
collar = (
    cq.Workplane("XY")
    .circle(R_OUT)
    .circle(R_IN)
    .extrude(H)
)
collar = collar.faces(">Z").edges().chamfer(0.8)
collar = collar.faces("<Z").edges().chamfer(0.8)

# ---------------- clamp tabs (+X side) ----------------
tab = (
    cq.Workplane("XY")
    .box(TAB_L, TAB_T, TAB_H)
    .translate((R_OUT - 5.0 + TAB_L/2, SLIT_W/2 + TAB_T/2, H/2))
)
tab2 = tab.mirror("XZ")

# ---------------- motor mounting plate (-X side) ----------------
plate = (
    cq.Workplane("YZ")
    .center(0, H/2)
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .translate((PLATE_X0, 0, 0))
    .edges("|X").fillet(6.0)
)

part = collar.union(tab).union(tab2).union(plate)

# ---------------- clamping slit ----------------
slit = (
    cq.Workplane("XY")
    .box(34.0, SLIT_W, H + 6.0)
    .translate((14.0 + 17.0, 0, H/2))
)
part = part.cut(slit)

# ---------------- clamp bolt hole ----------------
part = part.cut(
    cq.Workplane("XZ").center(BOLT_X, H/2).circle(BOLT_R).extrude(20.0, both=True)
)

# ---------------- motor pilot holes (M3 self-tapping) ----------------
holes = (
    cq.Workplane("YZ")
    .pushPoints([(-10, -10), (10, -10), (-10, 10), (10, 10)])
    .circle(1.4)
    .extrude(6.0)
    .translate((PLATE_X0, 0, H/2))
)
part = part.cut(holes)

result = part