import cadquery as cq

W = 25.0          # width in Y
L = 90.0          # overall length in X

# ---- side profile in the (x, z) plane, drawn in XY then stood up ----
prof = (
    cq.Workplane("XY")
    .moveTo(0, 0)                       # rear bottom
    .lineTo(50, 0)                      # bottom face (jaw + riser foot)
    .lineTo(62, 15.82)                  # gusset up to cradle underside
    .threePointArc((72, 12.0), (82, 15.82))   # cradle underside (R15, concave up)
    .lineTo(90, 18.0)                   # front underside
    .lineTo(90, 25.0)                   # front face
    .lineTo(82, 22.82)                  # front lip of the seat
    .threePointArc((72, 19.0), (62, 22.82))   # 15 mm curved seat (R15)
    .lineTo(50, 25.0)                   # back ridge of the cradle
    .lineTo(21.5, 25.0)                 # top of front jaw lip
    .lineTo(21.5, 21.0)                 # lip inner face
    .lineTo(23.0, 21.0)                 # lip underside
    .lineTo(23.0, 3.0)                  # front jaw wall inner face
    .lineTo(3.0, 3.0)                   # cavity floor
    .lineTo(3.0, 21.0)                  # rear jaw wall inner face
    .lineTo(4.5, 21.0)                  # rear lip underside
    .lineTo(4.5, 25.0)                  # rear lip inner face
    .lineTo(0, 25.0)                    # rear top
    .close()
)

body = prof.extrude(W)
body = body.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, W / 2.0, 0))

# ---- lightening window through the riser (open to the underside) ----
body = body.cut(
    cq.Workplane("XY").box(15.0, 40.0, 20.0).translate((37.5, 12.5, 5.0))
)

# ---- two 4 mm drainage holes through the seat ----
for hy in (-6.5, 6.5):
    body = body.cut(
        cq.Workplane("XY").center(72, hy).circle(2.0).extrude(30.0)
    )

# ---- round every edge, backing off if a radius is too big for a feature ----
result = body
for r in (1.2, 1.0, 0.8, 0.6, 0.4, 0.25):
    try:
        cand = body.edges().fillet(r)
        if cand.val().isValid() and cand.val().Volume() > 0:
            result = cand
            break
    except Exception:
        continue