import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 160.0, 90.0, 60.0      # overall length (X), depth (Y), height (Z)
T       = 1.5                    # wall thickness
BASE    = 4.0                    # base thickness (flat base)
LIP     = 15.0                   # front lip height
SLOT_W  = 22.0                   # slot width
PITCH   = 25.0                   # slot centre-to-centre spacing
N       = 6                      # number of slots
DIV_T   = PITCH - SLOT_W         # divider thickness = 3.0

INNER_W = W - 2 * T                              # 87.0 clear depth
GROUP_L = N * SLOT_W + (N - 1) * DIV_T           # 147.0 slot group length

def box(l, w, h, cx=0.0, cy=0.0, z0=0.0):
    """Axis aligned box, centred in X/Y at (cx,cy), sitting from z0 up to z0+h."""
    return (cq.Workplane("XY")
            .box(l, w, h, centered=(True, True, False))
            .translate((cx, cy, z0)))

parts = []
# flat base plate
parts.append(box(L, W, BASE))
# back wall (full height)
parts.append(box(L, T, H, cy=W / 2 - T / 2))
# end walls (full height). Thickness absorbs the surplus so that all six
# slots come out exactly 22 mm wide on a 25 mm pitch.
END_T = (L - GROUP_L) / 2        # 6.5 mm
parts.append(box(END_T, W, H, cx=-(L / 2 - END_T / 2)))
parts.append(box(END_T, W, H, cx=L / 2 - END_T / 2))
# front lip (15 mm tall)
parts.append(box(L, T, LIP, cy=-(W / 2 - T / 2)))

# five internal dividers -> six 22 mm slots on a 25 mm pitch
for i in range(N - 1):
    cx = -GROUP_L / 2 + SLOT_W + DIV_T / 2 + i * PITCH
    # front face flush with lip inner face (y=-43.5), back sunk 0.5 into back wall,
    # bottom sunk 1 mm into the base plate for a clean fuse
    parts.append(box(DIV_T, 88.5, (H - BASE) + 1.0, cx=cx, cy=0.75, z0=BASE - 1.0))

result = parts[0]
for p in parts[1:]:
    result = result.union(p)

result = result.clean()