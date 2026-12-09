import cadquery as cq

# ---------------- parameters (mm) ----------------
HUB_DIA     = 12.0   # hub outside diameter
HEIGHT      = 10.0   # overall height / hub height
SPAN        = 24.0   # tip-to-tip wing span
HOLE_DIA    = 8.2    # clearance hole for M8 stud
WING_THK    = 4.0    # wing plate thickness
WING_ROOT_H = 8.0    # wing height where it meets the hub
WING_TIP_H  = 3.0    # wing height at the tip

R_HUB = HUB_DIA / 2.0
R_TIP = SPAN / 2.0

# ---------------- hub ----------------
hub = cq.Workplane("XY").circle(R_HUB).extrude(HEIGHT)

# ---------------- wings ----------------
# single symmetric trapezoidal plate drawn in the XZ plane, extruded +/-2 in Y
wing = (
    cq.Workplane("XZ")
    .polyline([
        (-R_TIP, 0.0),
        ( R_TIP, 0.0),
        ( R_TIP, WING_TIP_H),
        ( R_HUB, WING_ROOT_H),
        (-R_HUB, WING_ROOT_H),
        (-R_TIP, WING_TIP_H),
    ])
    .close()
    .extrude(WING_THK / 2.0, both=True)
)

part = hub.union(wing)

# soften the four wing-cheek / hub junction edges (vertical blend)
junction = part.edges("|Z").filter(
    lambda e: abs(abs(e.Center().y) - WING_THK / 2.0) < 1e-4 and abs(e.Center().x) < R_HUB + 1.0
)
try:
    filleted = part.fillet(1.0, junction)
    if filleted.isValid():
        part = filleted
except Exception:
    pass

# ---------------- M8 clearance bore ----------------
bore = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(HOLE_DIA / 2.0)
    .extrude(HEIGHT + 2.0)
)
part = part.cut(bore)

result = part