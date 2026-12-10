import cadquery as cq
from math import pi

# ------------------------------------------------------------------
# Fuel funnel for a lawnmower can - printed spout-down, no supports
# ------------------------------------------------------------------
def fuse_all(shapes):
    wp = cq.Workplane("XY").add(shapes[0])
    for s in shapes[1:]:
        wp = wp.union(s)
    return wp

def as_solid(sh):
    if isinstance(sh, cq.Solid):
        return sh
    return sh.Solids()[0]

def circ_edges(sh, z, r, tol=0.15):
    res = []
    for e in sh.Edges():
        if e.geomType() != "CIRCLE":
            continue
        c = e.Center()
        if abs(c.z - z) > tol:
            continue
        if abs(e.Length() / (2.0 * pi) - r) <= tol:
            res.append(e)
    return res

# ---- profile dimensions (mm) ----
TIP_R, TIP_H = 9.3, 2.0          # flared spout tip / base pad
SPOUT_R = 8.7                    # spout OD 17.4
SPOUT_TOP = 28.0                 # end of straight spout
CONE_TOP = 80.0                  # top of main cone
MOUTH_R = 37.0                   # cone OD 74
RIM_R = 40.0                     # mouth rim OD 80
TOP_Z = 86.0                     # overall height
BORE_R = 6.0                     # spout bore ID 12
BORE_CH = 6.8                    # bore inlet chamfer
INNER_TOP_R = 34.4               # mouth ID 68.8

outer = [
    cq.Solid.makeCone(TIP_R, SPOUT_R, TIP_H, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)),
    cq.Solid.makeCylinder(SPOUT_R, SPOUT_TOP - TIP_H, cq.Vector(0, 0, TIP_H), cq.Vector(0, 0, 1)),
    cq.Solid.makeCone(SPOUT_R, MOUTH_R, CONE_TOP - SPOUT_TOP, cq.Vector(0, 0, SPOUT_TOP), cq.Vector(0, 0, 1)),
    cq.Solid.makeCone(MOUTH_R, RIM_R, TOP_Z - CONE_TOP, cq.Vector(0, 0, CONE_TOP), cq.Vector(0, 0, 1)),
]

cav = [
    cq.Solid.makeCone(BORE_CH, BORE_R, TIP_H, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)),
    cq.Solid.makeCylinder(BORE_R, SPOUT_TOP - TIP_H, cq.Vector(0, 0, TIP_H), cq.Vector(0, 0, 1)),
    cq.Solid.makeCone(BORE_R, INNER_TOP_R, CONE_TOP - SPOUT_TOP, cq.Vector(0, 0, SPOUT_TOP), cq.Vector(0, 0, 1)),
    cq.Solid.makeCylinder(INNER_TOP_R, 12.0, cq.Vector(0, 0, CONE_TOP), cq.Vector(0, 0, 1)),
]

sol = as_solid(as_solid(fuse_all(outer).val()).cut(as_solid(fuse_all(cav).val())))

# ---- blend the outside: neck, rim junction and mouth edges ----
sol = as_solid(sol.fillet(1.0, circ_edges(sol, TIP_H, SPOUT_R)))
sol = as_solid(sol.fillet(5.0, circ_edges(sol, SPOUT_TOP, SPOUT_R)))
sol = as_solid(sol.fillet(2.0, circ_edges(sol, CONE_TOP, MOUTH_R)))
sol = as_solid(sol.fillet(2.0, circ_edges(sol, TOP_Z, RIM_R)))
sol = as_solid(sol.fillet(1.5, circ_edges(sol, TOP_Z, INNER_TOP_R)))

result = as_solid(sol)