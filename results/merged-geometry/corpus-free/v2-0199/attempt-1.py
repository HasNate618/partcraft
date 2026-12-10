import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 100.0, 70.0, 12.0      # outer size of the tray
t       = 3.5                    # wall thickness
floor_t = 2.5                    # floor thickness
R       = 8.0                    # outer corner radius
fin_t   = 1.5                    # fin thickness
fin_h   = 7.0                    # fin height above the floor
n_slots = 13                     # number of paperclip channels

# ---------------- tray body ----------------
body = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H)
    .edges("|Z").fillet(R)
)

# ---------------- hollow it out ----------------
Wi, Di = W - 2 * t, D - 2 * t
cavity = (
    cq.Workplane("XY")
    .workplane(offset=floor_t)
    .rect(Wi, Di)
    .extrude(H - floor_t + 1.0)
    .edges("|Z").fillet(max(R - t, 1.0))
)
body = body.cut(cavity)

# ---------------- channel fins ----------------
slot_w = (Wi - (n_slots - 1) * fin_t) / n_slots      # equal channel width
pitch  = slot_w + fin_t
x0     = -Wi / 2 + slot_w + fin_t / 2                # centre of first fin
xs     = [x0 + i * pitch for i in range(n_slots - 1)]

fins = None
for x in xs:
    f = (
        cq.Workplane("XY")
        .workplane(offset=floor_t)
        .center(x, 0.0)
        .rect(fin_t, Di)
        .extrude(fin_h)
    )
    fins = f if fins is None else fins.union(f)

# soften the fin tips
fins = fins.edges(">Z").chamfer(0.4)

# ---------------- assemble + dress edges ----------------
result = body.union(fins)
result = result.edges(">Z").chamfer(0.5)             # wall rim chamfer