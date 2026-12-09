import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 220.0    # overall width
BASE_D   = 165.0    # base depth
BASE_T   = 6.0      # base thickness
LEDGE_D  = 14.0     # front ledge depth
LEDGE_H  = 18.0     # front ledge height (buries 2 mm into base)
PANEL_T  = 6.0      # back panel thickness
PANEL_L  = 208.0    # back panel length
TILT     = 20.0     # back panel lean from vertical (deg)
PANEL_Y  = 100.0    # Y where panel front face meets base top
PANEL_Z  = 4.0
RIB_T    = 6.0      # side rib thickness
RIB_TOP  = 120.0    # rib top height

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .box(W, BASE_D, BASE_T, centered=(True, True, False))
        .translate((0, BASE_D / 2, 0)))
base = base.edges("|Z").fillet(14.0)

# ---------------- front book ledge ----------------
ledge = (cq.Workplane("XY")
         .box(W, LEDGE_D, LEDGE_H, centered=(True, False, False))
         .translate((0, 0, 4.0)))
ledge = ledge.edges(">Z and |X").fillet(4.0)

# ---------------- tilted back panel ----------------
panel = cq.Workplane("XY").box(W, PANEL_T, PANEL_L, centered=(True, False, False))
panel = panel.edges(">Z and |Y").fillet(22.0)
panel = panel.rotate((0, 0, 0), (1, 0, 0), -TILT).translate((0, PANEL_Y, PANEL_Z))

# ---------------- side ribs (gussets) ----------------
rib_profile = [(40.0, 2.0), (101.0, 2.0), (144.0, RIB_TOP), (115.0, RIB_TOP)]
rib = cq.Workplane("YZ").polyline(rib_profile).close().extrude(RIB_T)
rib_r = rib.translate((W / 2 - RIB_T, 0, 0))
rib_l = rib.translate((-W / 2, 0, 0))

# ---------------- page-holder leaf springs ----------------
def leaf_solid(sign):
    secs = []
    N = 12
    for i in range(N + 1):
        u = i / N
        x = sign * (107.0 - 25.0 * u * u)   # curves inward toward the page
        y = 130.0 + 35.0 * u                # leans forward off the panel
        z = 100.0 + 140.0 * u
        s = 1.0 if u <= 0.7 else 1.0 - 0.4 * (u - 0.7) / 0.3
        secs.append(cq.Workplane("XY", origin=(x, y, z)).rect(6.0 * s, 3.0 * s).val())
    return cq.Solid.makeLoft(secs, ruled=False)

leaf_r = cq.Workplane("XY").newObject([leaf_solid(1.0)])
leaf_l = cq.Workplane("XY").newObject([leaf_solid(-1.0)])

# ---------------- assemble ----------------
result = (base.union(ledge).union(panel)
          .union(rib_r).union(rib_l)
          .union(leaf_r).union(leaf_l))