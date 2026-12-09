import cadquery as cq

# ============================================================
#  Hanging shower caddy - hooks over the shower-arm pipe
#  USE orientation:  X = width, Y = depth (0 at wall), Z = height
#  Print orientation: laid on its side so every wall is vertical
# ============================================================

W, D, H = 190.0, 95.0, 215.0
HW = W / 2.0
T_BACK, T_FLOOR, T_SIDE = 6.0, 4.0, 6.0
RIM = 30.0
S2_Z, S2_D, S2_RIM = 160.0, 72.0, 28.0
HOOK_HW, HOOK_D, HOOK_Z0 = 32.0, 16.0, 160.0
NOTCH_HW, NOTCH_Z0 = 16.0, 187.0


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


solids = [
    box(-HW, HW, 0, T_BACK, 0, H),                        # back panel
    box(-HW, HW, 0, D, 0, T_FLOOR),                       # lower shelf floor
    box(-HW, -HW + T_SIDE, 0, D, 0, RIM),                 # lower side wall L
    box(HW - T_SIDE, HW, 0, D, 0, RIM),                   # lower side wall R
    box(-HW, HW, D - T_SIDE, D, 0, RIM),                  # lower front lip
    box(-3, 3, 0, D - T_SIDE, T_FLOOR, S2_Z),             # centre divider
    box(-HW, HW, 0, S2_D, S2_Z, S2_Z + T_FLOOR),          # upper shelf floor
    box(-HW, -HW + T_SIDE, 0, S2_D, S2_Z, S2_Z + S2_RIM), # upper side wall L
    box(HW - T_SIDE, HW, 0, S2_D, S2_Z, S2_Z + S2_RIM),   # upper side wall R
    box(-HW, HW, S2_D - T_SIDE, S2_D, S2_Z, S2_Z + S2_RIM),  # upper front lip
    box(-HOOK_HW, HOOK_HW, 0, HOOK_D, HOOK_Z0, H),        # hanger boss
]

# 45 deg gussets under the upper shelf: printable, and they brace the shelf
for gx in (-46, 0, 46):
    g = (cq.Workplane("XZ")
         .polyline([(0, S2_Z - 30), (0, S2_Z), (30, S2_Z)])
         .close()
         .extrude(6)
         .translate((gx - 3, 0, 0)))
    solids.append(g)

part = solids[0]
for s in solids[1:]:
    part = part.union(s)

part = part.cut(box(-NOTCH_HW, NOTCH_HW, -1, HOOK_D + 1, NOTCH_Z0, H + 1))

drill = None
holes = []
for x in (-60, -25, 25, 60):
    for y in (22, 47, 72):
        holes.append((x, y, -1, T_FLOOR + 1))
for x in (-60, -25, 25, 60):
    for y in (20, 38, 56):
        holes.append((x, y, S2_Z - 1, S2_Z + T_FLOOR + 1))
for (x, y, z0, z1) in holes:
    d = (cq.Workplane("XY").center(x, y).circle(3.0)
         .extrude(z1 - z0).translate((0, 0, z0)))
    drill = d if drill is None else drill.union(d)
part = part.cut(drill)

# print orientation: back panel on the bed, front lips up
part = part.rotate((0, 0, 0), (1, 0, 0), -90)
part = part.translate((0, 0, D))
result = part