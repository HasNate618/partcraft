import cadquery as cq
import math

hub_r = 10.0
hub_h = 14.0
span  = 40.0
wing_h = 22.0
root_t = 5.0
tip_t  = 3.0
tip_x  = span / 2.0

hub = cq.Workplane("XY").circle(hub_r).extrude(hub_h)

def wing_wire(x, hw, z_top):
    z_bot = hub_h
    z_arc = z_top - 2.5
    return (cq.Workplane("YZ", origin=(x, 0, 0))
            .moveTo(-hw, z_bot)
            .lineTo(hw, z_bot)
            .lineTo(hw, z_arc)
            .threePointArc((0, z_top), (-hw, z_arc))
            .close()
            .wire().val())

slope = (root_t - tip_t) / 2.0 / (tip_x - hub_r)
x_in = hub_r - 2.0
hw_in = root_t / 2.0 + slope * 2.0
w_root = wing_wire(x_in, hw_in, hub_h + wing_h)
w_tip  = wing_wire(tip_x, tip_t / 2.0, hub_h + wing_h - 9.0)
wing_r = cq.Workplane(obj=cq.Solid.makeLoft([w_root, w_tip]))
wing_l = wing_r.mirror("YZ")

nut = hub.union(wing_r).union(wing_l)

class JunctionSelector(cq.Selector):
    def filter(self, objectList):
        out = []
        for e in objectList:
            try:
                pts = [e.positionAt(t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
            except Exception:
                continue
            ok = True
            for p in pts:
                r = math.hypot(p.x, p.y)
                if abs(r - hub_r) > 0.2 or p.z < hub_h - 0.05:
                    ok = False
                    break
            if ok:
                out.append(e)
        return out

sel = nut.edges(JunctionSelector())
edges = sel.vals()
for e in edges:
    bb = e.BoundingBox()
    print("EDGE", e.geomType(), "z", round(bb.zmin,2), round(bb.zmax,2),
          "x", round(bb.xmin,2), round(bb.xmax,2), "y", round(bb.ymin,2), round(bb.ymax,2))

result = nut