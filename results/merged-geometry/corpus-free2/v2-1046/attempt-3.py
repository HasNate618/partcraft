import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
R_OUT      = 29.0     # outer radius  -> 58 mm dia knurled body
H_CAP      = 24.0     # overall height
EDGE_CHAM  = 1.5      # chamfer on outer top/bottom edges

R_BORE     = 22.1     # internal thread crest radius (bore 44.2 mm)
R_ROOT     = 24.1     # internal thread root radius  (48.2 mm)
PITCH      = 4.0      # coarse thread, quick to twist
CAVITY_TOP = 17.5     # depth of internal cavity (top wall 6.5 mm)
LEAD_IN    = 1.2      # conical thread lead-in at the mouth

N_FLUTES   = 30       # knurl flutes per direction
TILT       = 30.0     # diamond knurl helix angle from vertical
DEPTH      = 1.8      # knurl groove depth

# ---------------- outer body ----------------
body = cq.Workplane("XY").circle(R_OUT).extrude(H_CAP)
body = body.faces(">Z").edges().chamfer(EDGE_CHAM)
body = body.faces("<Z").edges().chamfer(EDGE_CHAM)

# ---------------- internal cavity ----------------
body = body.cut(cq.Workplane("XY").circle(R_BORE).extrude(CAVITY_TOP))
cone = cq.Solid.makeCone(R_BORE + LEAD_IN, R_BORE, LEAD_IN,
                         cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
body = body.cut(cq.Workplane("XY").newObject([cone]))

# ---------------- internal helical thread ----------------
r_h = 0.5 * ((R_BORE - 0.25) + R_ROOT)          # 22.975 mean sweep radius
z0  = -1.0
helix = cq.Wire.makeHelix(pitch=PITCH, height=16.5, radius=r_h).translate(cq.Vector(0, 0, z0))
prof = (cq.Workplane("XZ")
        .moveTo(R_BORE - 0.25, z0 - 1.3)
        .lineTo(R_ROOT,        z0 - 0.45)
        .lineTo(R_ROOT,        z0 + 0.45)
        .lineTo(R_BORE - 0.25, z0 + 1.3)
        .close())
body = body.cut(prof.sweep(helix, isFrenet=True))

# ---------------- diamond knurl ----------------
def flute(ang_deg, sign):
    apex = R_OUT - DEPTH
    return (cq.Workplane("XY")
            .polyline([(apex, 0.0),
                       (R_OUT + 1.5,  DEPTH + 1.5),
                       (R_OUT + 1.5, -(DEPTH + 1.5))])
            .close()
            .extrude(34.0)
            .translate((0, 0, -5.0))
            .rotate(cq.Vector(0, 0, H_CAP / 2), cq.Vector(1, 0, H_CAP / 2), TILT * sign)
            .rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang_deg))

a_tools = [flute(i * 360.0 / N_FLUTES, 1) for i in range(N_FLUTES)]
b_tools = [flute(i * 360.0 / N_FLUTES + 180.0 / N_FLUTES, -1) for i in range(N_FLUTES)]
s = body.val().cut(*[w.val() for w in a_tools])
s = s.cut(*[w.val() for w in b_tools])
body = cq.Workplane("XY").newObject([s])

result = body