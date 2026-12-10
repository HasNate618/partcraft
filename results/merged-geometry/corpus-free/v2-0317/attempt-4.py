import math
import cadquery as cq

# ---------------- parameters (mm) ----------------
spout_od = 14.0          # spout outside diameter (fits a grinder fill hole)
wall     = 1.6           # print wall thickness (4 perimeters @ 0.4)
spout_h  = 12.0          # straight spout length
top_od   = 60.0          # mouth diameter
total_h  = 50.0          # overall height

r_so = spout_od / 2.0            # 7.0   spout outer radius
r_si = r_so - wall               # 5.4   spout bore radius
r_to = top_od / 2.0              # 30.0  mouth outer radius
r_ti = r_to - wall               # 28.4  mouth inner radius
lip  = 0.5                       # rounding on the outer mouth rim
ch   = 0.6                       # lead-in chamfer at the spout tip

# ---- fillet geometry for the outer mouth rim (cone meeting the flat rim) ----
ux = (r_to - r_so) / math.hypot(r_to - r_so, total_h - spout_h)
uy = (total_h - spout_h) / math.hypot(r_to - r_so, total_h - spout_h)
nx, ny = uy, -ux                       # outward normal of the outer cone
Cz = total_h - lip                     # fillet centre height
Cx = r_so + (-lip - ny * (Cz - spout_h)) / nx
Dx, Dy = Cx + lip * nx, Cz + lip * ny   # tangent point on the cone
Fx = Cx                                # tangent point on the flat rim
bx, by = nx + 0.0, ny + 1.0
bl = math.hypot(bx, by)
Mx, My = Cx + lip * bx / bl, Cz + lip * by / bl   # arc mid point

# ---------------- revolved profile (x = radius, y = height) ----------------
prof = (
    cq.Workplane("XZ")
    .moveTo(r_so - ch, 0.0)
    .lineTo(r_so, ch)                      # lead-in chamfer at the spout tip
    .lineTo(r_so, spout_h)                 # straight spout, outside
    .lineTo(Dx, Dy)                        # conical body, outside
    .threePointArc((Mx, My), (Fx, total_h))  # soft outer mouth lip
    .lineTo(r_ti, total_h)                 # flat rim land
    .lineTo(r_si, spout_h)                 # conical body, inside
    .lineTo(r_si, 0.0)                     # straight spout, inside
    .close()
)

result = prof.revolve(360, (0, 0, 0), (0, 1, 0))