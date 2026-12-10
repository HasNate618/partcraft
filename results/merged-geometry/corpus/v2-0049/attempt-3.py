import cadquery as cq
from cadquery import selectors

# ---------------- parameters (mm) ----------------
L, W, H, TIP = 150.0, 60.0, 45.0, 6.0      # wedge: length, width, back height, tip thickness
POCKET_D, PX0, PX1, PY = 2.2, 8.0, 138.0, 24.0   # rubber-pad recess in the base
TAB_T, TAB_W, TAB_Z0, TAB_Z1 = 14.0, 34.0, 38.0, 66.0
TAB_X0 = L - TAB_T
HOLE_R, HOLE_Z = 5.5, 55.0                 # lanyard hole in the tab

def bs(lo, hi):
    return selectors.BoxSelector(lo, hi)

# ---------------- wedge body ----------------
body = (cq.Workplane("XZ")
        .moveTo(0, 0).lineTo(L, 0).lineTo(L, H).lineTo(0, TIP).close()
        .extrude(W / 2.0, both=True))

body = body.edges(bs((L - 0.5, -40, H - 0.5), (L + 0.5, 40, H + 0.5))).fillet(10.0)   # back top
body = body.edges(bs((L - 0.5, -40, -0.5), (L + 0.5, 40, 0.5))).fillet(7.0)           # back bottom
body = body.edges(bs((-0.5, -40, TIP - 0.5), (0.5, 40, TIP + 0.5))).fillet(2.5)       # nose
body = body.edges(bs((60, -31, 18), (85, 31, 33))).fillet(4.0)                        # ramp sides
body = body.edges(bs((-1, -31, -1), (1, -29.6, 8))).fillet(1.0)                       # tip corners
body = body.edges(bs((-1, 29.6, -1), (1, 31, 8))).fillet(1.0)

# ---------------- rubber-pad recess in the base (ribbed for clean bridging) ----------
pocket = (cq.Workplane("XY")
          .box(PX1 - PX0, 2 * PY, POCKET_D + 1.0, centered=(False, True, False))
          .translate((PX0, 0, -1.0)))
body = body.cut(pocket)
for yy in (-15.0, 0.0, 15.0):
    rib = (cq.Workplane("XY")
           .box(PX1 - PX0, 5.0, POCKET_D + 0.2, centered=(False, True, False))
           .translate((PX0, yy, 0.0)))
    body = body.union(rib)

# ---------------- rear pull tab with lanyard hole ----------------
tab = (cq.Workplane("XY")
       .box(TAB_T, TAB_W, TAB_Z1 - TAB_Z0, centered=(False, True, False))
       .translate((TAB_X0, 0, TAB_Z0)))
tab = tab.edges(bs((TAB_X0 - 1, -20, TAB_Z1 - 0.5), (L + 1, 20, TAB_Z1 + 0.5))).fillet(5.0)
body = body.union(tab)

hole = (cq.Workplane("YZ").center(0, HOLE_Z).circle(HOLE_R).extrude(60.0)
        .translate((125.0, 0, 0)))
body = body.cut(hole)

result = body