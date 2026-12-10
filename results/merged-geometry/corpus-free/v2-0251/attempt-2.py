import cadquery as cq

L       = 200.0   # overall square
H       = 50.0    # frame height
T       = 2.0     # wall thickness
CAV     = 96.0    # compartment clear size
DIV     = L - 2*T - 2*CAV          # = 4.0  central cross (two 2 mm walls back to back)
OFF     = T + CAV/2                # = 50.0 cavity centre offset from part centre
FOOT_H  = 8.0     # foot height
FOOT    = 12.0    # foot square size

# ---- frame: 200 x 200 x 50 lattice, z = FOOT_H .. FOOT_H+H ----
frame = (cq.Workplane("XY")
         .box(L, L, H, centered=(True, True, False))
         .translate((0, 0, FOOT_H)))

# ---- four 96 x 96 through-cavities (open top and bottom) ----
for sx in (-1, 1):
    for sy in (-1, 1):
        cav = (cq.Workplane("XY")
               .box(CAV, CAV, H + 1.0, centered=(True, True, False))
               .translate((sx*OFF, sy*OFF, FOOT_H)))
        frame = frame.cut(cav)

# ---- four 12 x 12 x 8 corner feet, flush with the outside corners ----
c = L/2 - FOOT/2
feet = (cq.Workplane("XY")
        .pushPoints([(-c, -c), (c, -c), (-c, c), (c, c)])
        .box(FOOT, FOOT, FOOT_H, centered=(True, True, False)))

result = frame.union(feet).clean()

print("solids:", len(result.solids().vals()))
print("volume:", result.val().Volume())