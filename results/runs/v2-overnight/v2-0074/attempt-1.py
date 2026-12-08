import cadquery as cq
import math

# ---------------------------------------------------------------
# Two-wing thumb (butterfly) nut, all dimensions in mm
#  - tip-to-tip span 40 mm (wing tips at x = +/-20)
#  - hub: 20 mm OD, 14 mm tall, M10x1.5 internal thread full height
#  - wings: 22 mm above hub top, 5 mm thick at root tapering to
#    3 mm at the tip, 2 mm fillets where wings meet the hub
# ---------------------------------------------------------------

hub_r = 10.0        # hub outer radius (20 mm OD)
hub_h = 14.0        # hub height, thread runs full height
span  = 40.0        # tip-to-tip span
wing_h = 22.0       # wing height above hub top
root_t = 5.0        # wing thickness at root (hub surface)
tip_t  = 3.0        # wing thickness at tip
tip_x  = span / 2.0 # 20 mm

# ---- hub ----
hub = cq.Workplane("XY").circle(hub_r).extrude(hub_h)

# ---- wing cross-sections (YZ plane at given x) ----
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

# taper: 5 mm thick at hub surface (x=10) -> 3 mm at tip (x=20)
slope = (root_t - tip_t) / 2.0 / (tip_x - hub_r)   # half-width loss per mm
x_in = hub_r - 2.0                                  # start inside hub for clean fuse
hw_in = root_t / 2.0 + slope * 2.0
w_root = wing_wire(x_in, hw_in, hub_h + wing_h)
w_tip  = wing_wire(tip_x, tip_t / 2.0, hub_h + wing_h - 9.0)
wing_r = cq.Workplane(obj=cq.Solid.makeLoft([w_root, w_tip]))
wing_l = wing_r.mirror("YZ")

nut = hub.union(wing_r).union(wing_l)

# ---- 2 mm fillets where the wings meet the hub ----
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

nut = nut.edges(JunctionSelector()).fillet(2.0)

# ---- M10x1.5 internal thread, full hub height ----
pitch = 1.5
r_min = 4.188      # M10x1.5 internal minor radius
r_maj = 5.05       # slight overshoot past major radius 5.0

bore = cq.Workplane("XY").circle(r_min).extrude(hub_h)

helix = cq.Wire.makeHelix(pitch, hub_h + 2 * pitch, r_min)
helix = helix.translate((0, 0, -pitch))
groove = (cq.Workplane("XZ")
          .center(r_min, 0)
          .polyline([(0, -0.75), (0, 0.75), (r_maj - r_min, 0)])
          .close()
          .sweep(cq.Workplane(obj=helix), isFrenet=True))

nut = nut.cut(bore).cut(groove)

result = nut