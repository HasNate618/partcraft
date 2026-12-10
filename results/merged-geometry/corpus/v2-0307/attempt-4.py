import cadquery as cq
import math


class CircleEdgeAt(cq.selectors.Selector):
    """Pick a full circular edge lying at height z with radius r (about the Z axis)."""

    def __init__(self, r, z, tol=0.35):
        self.r, self.z, self.tol = r, z, tol

    def filter(self, objectList):
        out = []
        for e in objectList:
            if e.geomType() != "circle":
                continue
            bb = e.BoundingBox()
            if (abs(bb.zmin - self.z) < self.tol and abs(bb.zmax - self.z) < self.tol
                    and abs(bb.xmax - self.r) < self.tol and abs(bb.xmin + self.r) < self.tol):
                out.append(e)
        return out


# ---- profile of the dish (radius, height) -------------------------------
p_apex        = (0.0, 1.5)     # underside relief
p_recess_edge = (22.5, 1.5)
p_recess_rim  = (24.0, 0.0)    # 45 deg chamfer down to the bed
p_base_edge   = (30.0, 0.0)    # flat seat ring, D60
p_rim_out     = (45.0, 20.0)   # D90 rim
p_rim_in      = (42.0, 20.0)   # 3 mm rim band

prof = (cq.Workplane("XZ")
        .moveTo(*p_apex)
        .lineTo(*p_recess_edge)
        .lineTo(*p_recess_rim)
        .lineTo(*p_base_edge)
        .lineTo(*p_rim_out)
        .lineTo(*p_rim_in)
        .threePointArc((21.0, 7.6), (10.0, 4.8))    # shallow bowl
        .threePointArc((7.2, 5.8), (5.2, 13.0))     # flared centre post
        .threePointArc((3.0, 15.2), (0.0, 16.0))    # domed post top
        .lineTo(*p_apex)
        .close())

result = prof.revolve(360, (0, 0), (0, 1))

# ---- soften the seat edge and both rim edges ---------------------------
for r, z, rad in ((30.0, 0.0, 2.0), (45.0, 20.0, 0.8), (42.0, 20.0, 0.8)):
    try:
        result = result.edges(CircleEdgeAt(r, z)).fillet(rad)
    except Exception as exc:          # keep the part if a cosmetic fillet fails
        print("fillet r=%.1f z=%.1f skipped: %s" % (r, z, exc))

solid = result.val()
bb = solid.BoundingBox()
print("valid=%s watertight=%s solids=%d" % (solid.isValid(), solid.Closed(),
                                            len(result.solids().vals())))
print("bbox %.1f x %.1f x %.1f mm" % (bb.xlen, bb.ylen, bb.zlen))
print("volume %.1f mm^3 -> %.1f g PLA" % (solid.Volume(), solid.Volume() * 0.00124))