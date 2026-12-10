import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W = 200.0          # width (board, shelf, ledge)
t = 4.0            # board thickness
Lb = 245.0         # board length along the slope
ANG = 20.0         # lean-back angle from vertical
c20 = math.cos(math.radians(ANG))
s20 = math.sin(math.radians(ANG))

# ---- board plane geometry (side view, Y = depth, Z = height) ----
A = (0.0, 6.0)                              # board front face at shelf level
Ptop_f = (A[0] - Lb * s20, A[1] + Lb * c20)         # top of front face
Ptop_b = (Ptop_f[0] - t * c20, Ptop_f[1] - t * s20)  # top of back face
B0 = (A[0] - t * c20, A[1] - t * s20)                # back face lower ref

def back_pt(z):
    s = (z - B0[1]) / c20
    return (B0[0] - s * s20, z)

P_b100 = back_pt(100.0)     # back face where the rear brace meets it

# ---------------- master side profile ----------------
profile = [
    (26.0, 0.0),        # front bottom of base
    (26.0, 24.0),       # outer face of music ledge
    (22.0, 24.0),       # ledge top
    (22.0, 6.0),        # inner face of ledge
    A,                  # shelf surface meets board front face
    Ptop_f,             # up the board front face
    Ptop_b,             # board top edge
    P_b100,             # down the board back face
    (-95.0, 45.0),      # rear brace diagonal
    (-95.0, 0.0),       # rear of base
]

gross = (cq.Workplane("YZ")
         .polyline(profile).close()
         .extrude(W)
         .translate((-W / 2, 0, 0)))

# ---------------- rear pocket: leaves only the 4 mm side gussets ----------------
o = 0.4                                   # eat 0.4 mm into the board back (never coplanar)
O0 = (B0[0] + o * c20, B0[1] + o * s20)

def off_pt(z):
    s = (z - O0[1]) / c20
    return (O0[0] - s * s20, z)

pocket_prof = [off_pt(6.0), off_pt(105.0), (-110.0, 105.0), (-110.0, 6.0)]
pocket = (cq.Workplane("YZ")
          .polyline(pocket_prof).close()
          .extrude(2 * (W / 2 - t))          # 192 wide -> 4 mm gussets each side
          .translate((-(W / 2 - t), 0, 0)))

# ---------------- base lightening: front shelf + two rear feet ----------------
base_cut = (cq.Workplane("XY")
            .box(140.0, 89.0, 7.0, centered=(True, True, False))
            .translate((0, -50.5, -1.0)))    # x +/-70, y -95..-6, z -1..6

result = gross.cut(pocket).cut(base_cut)