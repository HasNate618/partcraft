import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
base_dia = 132.0          # footprint diameter
base_h   = 10.0           # base plate thickness
inner_r  = 41.0           # bottle bore radius (82 mm -> clearance for a 75-78 mm bottle)
wall     = 7.0
outer_r  = inner_r + wall
cup_h    = 24.0           # full ring socket height above base
collar_h = 148.0          # tall cradle height above base
gap_deg  = 110.0          # open front angle
fillet_r = 3.0


def tube(z0, h, r_out, r_in):
    outer = cq.Workplane("XY").workplane(offset=z0).circle(r_out).extrude(h)
    inner = (cq.Workplane("XY").workplane(offset=z0 - 1.0)
             .circle(r_in).extrude(h + 2.0))
    return outer.cut(inner)


# base plate
base = cq.Workplane("XY").circle(base_dia / 2.0).extrude(base_h)
base = base.faces(">Z").chamfer(2.0)

# socket: full ring that captures the bottle foot
cup = tube(base_h, cup_h, outer_r, inner_r)

# rear cradle: tall ring with a wedge removed at the front (+Y opening)
collar = tube(base_h, collar_h, outer_r, inner_r)
R = 150.0
a = math.radians(gap_deg / 2.0)
pts = [(0.0, 0.0),
       (R * math.sin(a), R * math.cos(a)),
       (R * math.sin(-a), R * math.cos(-a))]
wedge = (cq.Workplane("XY").polyline(pts).close()
         .extrude(base_h + collar_h + 4.0).translate((0, 0, -2.0)))
collar = collar.cut(wedge)


# soften the two open front edges of the cradle
class FrontSlotEdges(cq.Selector):
    def filter(self, objectList):
        picked = []
        for e in objectList:
            bb = e.BoundingBox()
            c = e.Center()
            if bb.zlen > 50.0 and c.y > 20.0 and 35.0 < math.hypot(c.x, c.y) < 55.0:
                picked.append(e)
        return picked


collar = collar.edges(FrontSlotEdges()).fillet(fillet_r)

body = base.union(cup).union(collar)

# relieve the underside with a 45 deg cone (no bridging, saves material,
# leaves a 14 mm wide flat contact rim on the counter)
relief = cq.Workplane(obj=cq.Solid.makeCone(
    (base_dia / 2.0) - 14.0, inner_r + 1.0, base_h,
    cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)))
relief = relief.union(
    cq.Workplane("XY").workplane(offset=-1.0)
    .circle((base_dia / 2.0) - 14.0).extrude(1.0))
body = body.cut(relief)

# soften the top rim
body = body.faces(">Z").chamfer(1.2)

result = body