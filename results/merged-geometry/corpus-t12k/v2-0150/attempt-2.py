import cadquery as cq

# ---------------------------------------------------------------
# Wheelie-bin lid latch  (single-piece, flat-plate, PETG)
# Coordinates:  u = Y (negative = outboard / away from bin)
#               v = Z (up)
# Reference:  u = 0  -> bin front wall OUTER face
#             v = 0  -> underside (bottom edge) of the lid's front skirt
# ---------------------------------------------------------------
W = 20.0          # width across the bin's front (X)

SKIRT_OUT = -6.0   # lid front skirt outer face (6 mm overhang assumed)
SKIRT_IN  = -2.0   # lid front skirt inner face (4 mm thick skirt)
LEG_I     = -6.4   # inner face of the hook's outer leg (0.4 mm clearance)
PAD_IN    = -1.0   # pad tip tucks 1 mm into the 2 mm skirt/wall gap
PAD_T     = 5.0    # pad thickness
STRAP_OUT = -10.0  # strap outer face
STRAP_IN  = -5.2   # strap inner face -> 5.2 mm clearance to bin front face
LEG_TOP   = 18.0   # top of the outer leg
LEDGE_Z   = -50.0  # underside of the front-handle recess top ledge
ARM_T     = 6.0    # thickness of the lower arm
ARM_IN    = 8.0    # arm reach into the handle recess


def prism(pts, w=W):
    """Extrude a (u,v) = (Y,Z) profile through w in X, centred on X=0."""
    return (cq.Workplane("YZ")
            .polyline(pts).close()
            .extrude(w)
            .translate((-w / 2.0, 0, 0)))


# --- 1. upper hook: outer leg + pad that sits under the lid's skirt edge
upper = prism([
    (STRAP_OUT, LEG_TOP),
    (LEG_I,     LEG_TOP),
    (LEG_I,     0.0),
    (PAD_IN,    0.0),
    (PAD_IN,    -PAD_T),
    (STRAP_OUT, -PAD_T),
])

# --- 2. vertical strap down the front of the bin (in tension)
strap = prism([
    (STRAP_OUT, -3.0),          # overlaps the pad for a clean union
    (STRAP_IN,  -3.0),
    (STRAP_IN,  LEDGE_Z - 2.0),
    (STRAP_OUT, LEDGE_Z - 2.0),
])

# --- 3. lower hook: pad pressed up under the handle recess' top ledge
arm = prism([
    (STRAP_OUT,   LEDGE_Z),
    (ARM_IN,      LEDGE_Z),
    (ARM_IN,      LEDGE_Z - ARM_T),
    (STRAP_OUT,   LEDGE_Z - ARM_T),
])

# --- 4. grip paddle so the clip can be pulled down / off for emptying
paddle = prism([
    (STRAP_OUT - 3.0, -14.0),
    (STRAP_IN,        -14.0),
    (STRAP_IN,        -21.0),
    (STRAP_OUT - 3.0, -21.0),
])
paddle = paddle.translate((0, 0, 0)).edges("|X").fillet(1.0) if False else paddle

clip = upper.union(strap).union(arm).union(paddle)

# --- lead-in chamfers (ease fitting into the skirt gap / under the ledge)
chamfer_pad = prism([
    (PAD_IN - 2.2,  0.4),
    (PAD_IN + 0.6,  0.4),
    (PAD_IN + 0.6, -1.4),
])
chamfer_arm = prism([
    (ARM_IN - 3.0, LEDGE_Z + 1.0),
    (ARM_IN + 1.0, LEDGE_Z + 1.0),
    (ARM_IN + 1.0, LEDGE_Z - 3.0),
])

result = clip.cut(chamfer_pad).cut(chamfer_arm).clean()