import cadquery as cq
import math

# Vent deflector, millimetres.
# Frame: X = width, +Y = forward (away from wall), +Z = up.
# Backplate 200 wide x 4 thick x 70 tall; rear hook wraps over a register
# lip 25 mm deep (25 mm clear gap between plate back and hook leg).
# Blade: 3 mm thick, 195 mm wide, sweeps 70 mm forward, rises 35 mm,
# tip leaves at 20 deg above horizontal. Two 15 mm tall side fins.

W = 200.0
BP_T = 4.0
BP_H = 70.0
LIP = 25.0
ARM_T = 4.0
LEG_DROP = 30.0

BLADE_T = 3.0
BLADE_W = 195.0
RUN = 70.0
RISE = 35.0
TIP_ANG = 20.0
FIN_H = 15.0
FIN_T = 3.0

# ---- backplate + hook over the register lip ----
back = cq.Workplane("XY").box(W, BP_T, BP_H, centered=(True, False, False))
arm = (cq.Workplane("XY")
       .box(W, LIP + ARM_T, ARM_T, centered=(True, False, False))
       .translate((0, -(LIP + ARM_T), BP_H - ARM_T)))
leg = (cq.Workplane("XY")
       .box(W, ARM_T, LEG_DROP, centered=(True, False, False))
       .translate((0, -(LIP + ARM_T), BP_H - LEG_DROP)))

# ---- blade centreline spline in the YZ plane ----
a0 = math.radians(40.0)
a1 = math.radians(TIP_ANG)
y0, z0 = BP_T, 5.0
path = (cq.Workplane("YZ")
        .moveTo(y0, z0)
        .spline([(y0 + 15, z0 + 8), (y0 + 35, z0 + 18),
                 (y0 + 55, z0 + 28), (y0 + RUN, z0 + RISE)],
                tangents=((math.cos(a0), math.sin(a0)),
                          (math.cos(a1), math.sin(a1))),
                includeCurrent=True))
edge = path.val()

# sample the spline and offset points along the in-plane normal
N = 48
def offset_pts(d):
    out = []
    for i in range(N + 1):
        u = i / N
        p = edge.positionAt(u)
        t = edge.tangentAt(u)
        ny, nz = -t.z, t.y          # rotate tangent 90 deg in YZ plane
        out.append((p.y + d * ny, p.z + d * nz))
    return out

def profile(d_top, d_bot):
    top = offset_pts(d_top)
    bot = offset_pts(d_bot)[::-1]
    return (cq.Workplane("YZ")
            .moveTo(*top[0]).spline(top[1:])
            .lineTo(*bot[0]).spline(bot[1:])
            .close())

# ---- blade: extrude the 3 mm thick curved profile across the width ----
blade = (profile(BLADE_T / 2, -BLADE_T / 2)
         .extrude(BLADE_W)
         .translate((-BLADE_W / 2, 0, 0)))

# ---- side fins: 15 mm above the blade surface, flush with blade ends ----
fin_r = (profile(BLADE_T / 2 + FIN_H, -BLADE_T / 2)
         .extrude(FIN_T).translate((BLADE_W / 2 - FIN_T, 0, 0)))
fin_l = (profile(BLADE_T / 2 + FIN_H, -BLADE_T / 2)
         .extrude(FIN_T).translate((-BLADE_W / 2, 0, 0)))

result = back.union(arm).union(leg).union(blade).union(fin_r).union(fin_l)