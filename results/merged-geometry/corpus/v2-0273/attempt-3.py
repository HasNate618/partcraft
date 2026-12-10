import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
# NOTE: the print bed is 250 x 210 x 210 mm, so the tray is sized to the
# largest envelope that fits: 250 mm overall = 240 body + 10 mm finger lip.
L_total = 250.0   # overall length X (240 tray body + 10 mm finger lip)
W       = 200.0   # overall width Y
H       = 15.0    # overall height Z
t       = 1.5     # wall and floor thickness
r_out   = 8.0     # outer corner radius
draft   = 2.0     # wall draft (deg)
lip     = 10.0    # front finger lip projection
lip_t   = 1.5     # finger lip thickness (same as sheet thickness)

td = math.tan(math.radians(draft))
L_body = L_total - lip          # 240 mm tray body
d = H * td                      # outward growth per side, base -> rim

def hx(z):  # half length of the outer body at height z
    return L_body / 2.0 - d + z * td

def hy(z):  # half width of the outer body at height z
    return W / 2.0 - d + z * td

S = math.sqrt(2.0) / 2.0

def rr_wire(hx_, hy_, rad, cx=0.0, z=0.0):
    """closed rounded-rectangle wire in plane z = const, centred at (cx, 0)"""
    x0, x1 = cx - hx_, cx + hx_
    y0, y1 = -hy_, hy_
    r = rad
    k = r * (1.0 - S)           # arc mid-point inset
    def v(x, y):
        return cq.Vector(x, y, z)
    edges = [
        cq.Edge.makeLine(v(x0 + r, y0), v(x1 - r, y0)),
        cq.Edge.makeThreePointArc(v(x1 - r, y0), v(x1 - k, y0 + k), v(x1, y0 + r)),
        cq.Edge.makeLine(v(x1, y0 + r), v(x1, y1 - r)),
        cq.Edge.makeThreePointArc(v(x1, y1 - r), v(x1 - k, y1 - k), v(x1 - r, y1)),
        cq.Edge.makeLine(v(x1 - r, y1), v(x0 + r, y1)),
        cq.Edge.makeThreePointArc(v(x0 + r, y1), v(x0 + k, y1 - k), v(x0, y1 - r)),
        cq.Edge.makeLine(v(x0, y1 - r), v(x0, y0 + r)),
        cq.Edge.makeThreePointArc(v(x0, y0 + r), v(x0 + k, y0 + k), v(x0 + r, y0)),
    ]
    return cq.Wire.assembleEdges(edges)

# ---- outer shell of the tray body: 2 deg draft on all four walls ----
body = cq.Solid.makeLoft([rr_wire(hx(0), hy(0), r_out, 0.0, 0.0),
                          rr_wire(hx(H), hy(H), r_out, 0.0, H)], ruled=True)

# ---- front finger lip: 10 mm flange at the rim, flush with the top face ----
zl = H - lip_t                                    # 13.5
lip_solid = cq.Solid.makeLoft(
    [rr_wire(hx(zl) + lip / 2, hy(zl), r_out, -lip / 2, zl),
     rr_wire(hx(H) + lip / 2, hy(H), r_out, -lip / 2, H)], ruled=True)
trim_x = -(hx(H) - t) + 0.1                       # just inside the tray mouth
trim = cq.Solid.makeBox(1000, 1000, 1000, cq.Vector(trim_x - 1000, -500, -500))
lip_solid = lip_solid.intersect(trim)

part = body.fuse(lip_solid)

# ---- hollow it out: 1.5 mm floor, 1.5 mm walls, fully open top ----
cavity = cq.Solid.makeLoft(
    [rr_wire(hx(t) - t, hy(t) - t, r_out - t, 0.0, t),
     rr_wire(hx(H + 5) - t, hy(H + 5) - t, r_out - t, 0.0, H + 5)], ruled=True)
part = part.cut(cavity)

result = cq.Workplane("XY").add(part)