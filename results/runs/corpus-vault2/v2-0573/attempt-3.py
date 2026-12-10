import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 360.0, 240.0, 80.0     # overall envelope
T_TOP, T_SIDE = 10.0, 5.0        # top plate / wall thickness
LIP_H, LIP_T = 25.0, 5.0         # rear riser lip height above the top surface
R_CORNER, R_FRONT = 3.0, 2.5     # softening radii

TOP_Z   = H - LIP_H              # top surface  = 55 mm
PLATE_B = TOP_Z - T_TOP          # plate underside = 45 mm

# ---------------- outer shell ----------------
body = cq.Workplane("XY").box(W, D, TOP_Z, centered=(True, True, False))
lip = (cq.Workplane("XY")
       .box(W, LIP_T, LIP_H, centered=(True, True, False))
       .translate((0, -(D - LIP_T) / 2.0, TOP_Z)))
body = body.union(lip).clean()

# ---------------- edge selectors ----------------
class CornerEdges(cq.selectors.Selector):
    """vertical edges of the four outer corners"""
    def filter(self, objectList):
        keep = []
        for e in objectList:
            if e.geomType() != "LINE":
                continue
            if abs(e.tangentAt(0.5).z) < 0.99:
                continue
            c = e.Center()
            if abs(abs(c.x) - W / 2.0) < 1.0 and abs(abs(c.y) - D / 2.0) < 1.0:
                keep.append(e)
        return keep

class FrontTopEdge(cq.selectors.Selector):
    """front edge of the top surface"""
    def filter(self, objectList):
        keep = []
        for e in objectList:
            if e.geomType() != "LINE":
                continue
            if abs(e.tangentAt(0.5).x) < 0.99:
                continue
            c = e.Center()
            if abs(c.y - D / 2.0) < 1.0 and abs(c.z - TOP_Z) < 1.0:
                keep.append(e)
        return keep

# ---------------- round the outer vertical corners ----------------
try:
    sel = body.edges(CornerEdges())
    if sel.size() > 0:
        body = sel.fillet(R_CORNER)
except Exception:
    pass

# ---------------- keyboard bay: open front + open bottom ----------------
bay_w = W - 2 * T_SIDE           # 350
bay_d = D - T_SIDE               # 235
bay = (cq.Workplane("XY")
       .box(bay_w, bay_d, PLATE_B + 10.0, centered=(True, True, False))
       .translate((0, D / 2.0 - bay_d / 2.0, -10.0)))
body = body.cut(bay).clean()

# ---------------- cable notch in the riser lip ----------------
notch = (cq.Workplane("XY")
         .box(40.0, LIP_T + 10.0, 15.0, centered=(True, True, False))
         .translate((0, -(D - LIP_T) / 2.0, H - 15.0)))
body = body.cut(notch)

# ---------------- soften the front edge of the top surface ----------------
try:
    sel2 = body.edges(FrontTopEdge())
    if sel2.size() > 0:
        body = sel2.fillet(R_FRONT)
except Exception:
    pass

result = body