import cadquery as cq

# ---- Wall cable raceway: modular snap-in channel segment -------------------
W       = 25.0     # overall width  (X)
D       = 18.0     # overall depth  (Y, away from wall)
L       = 220.0    # total segment length (Z)
TB      = 3.5      # back plate thickness
TW      = 2.0      # side wall thickness
IWH     = W / 2 - TW     # 10.5  inner half width -> 21 mm cavity
GAP     = 4.5      # half of the 9 mm throat between the two retention teeth
LIPB    = 12.0     # Y where the tooth undercut starts
LIPT    = 16.0     # Y of the tooth tip (throat)
LIPFX   = 7.5      # X of the tooth on the front face
SOCK    = 12.0     # socket depth at the bottom end
SPIG    = 12.0     # spigot length at the top end
SP_OUT  = 11.4     # spigot outer half width
SO_IN   = 11.6     # socket  inner half width  (0.2 mm clearance / side)


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def prism(pts, z0, z1):
    return (cq.Workplane("XY").polyline(pts).close()
            .extrude(z1 - z0).translate((0, 0, z0)))


# ---- 1. stock --------------------------------------------------------------
body = box(-W / 2, W / 2, 0, D, 0, L)

# ---- 2. constant channel profile ------------------------------------------
# open front slot between the teeth
body = body.cut(box(-GAP, GAP, TB, D + 1, -1, L + 1))
# cavity behind the teeth
body = body.cut(box(-IWH, IWH, TB, LIPB, -1, L + 1))
# tooth undercut (45 deg -> printable) and tooth guide ramp, both sides
for s in (1, -1):
    body = body.cut(prism([(s * GAP, LIPB), (s * IWH, LIPB), (s * GAP, LIPT)],
                          -1, L + 1))
    body = body.cut(prism([(s * GAP, LIPT), (s * GAP, D), (s * LIPFX, D)],
                          -1, L + 1))

# ---- 3. socket (bottom end) - receives the spigot of the segment below ----
# keeps its back plate, so every printed layer is one connected island
#body = body.cut(box(-SO_IN, SO_IN, TB - 0.01, D + 1, -1, SOCK))

# ---- 4. spigot (top end) - walls only, thinned from outside, no teeth -----
#body = body.cut(box(-W / 2 - 0.5, -SP_OUT, -1, D + 1, L - SPIG, L + 1))
#body = body.cut(box(SP_OUT, W / 2 + 0.5, -1, D + 1, L - SPIG, L + 1))
#body = body.cut(box(-W / 2 - 0.5, W / 2 + 0.5, -1, TB + 0.01, L - SPIG, L + 1))
#body = body.cut(box(-IWH, IWH, LIPB - 0.01, D + 1, L - SPIG, L + 1))

# ---- 5. countersunk wall-screw holes (heads flush with inner face) --------
HOLE_R = 2.1
CSK_R = 4.3
for z in (30.0, 120.0, 200.0):
    body = body.cut(cq.Workplane("XY").add(
        cq.Solid.makeCylinder(HOLE_R, 7.0,
                              cq.Vector(0, -1.0, z), cq.Vector(0, 1, 0))))
    body = body.cut(cq.Workplane("XY").add(
        cq.Solid.makeCone(HOLE_R, CSK_R, TB - 1.5,
                          cq.Vector(0, 1.5, z), cq.Vector(0, 1, 0))))

result = body.clean()