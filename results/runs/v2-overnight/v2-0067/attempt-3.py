import cadquery as cq
import math

# --- Star-shaped wing nut with M8 x 1.25 internal thread ---
H       = 12.0   # nut height (mm)
R_hub   = 9.0    # central hub radius
R_lobe  = 6.5    # radius of each rounded star lobe
R_polar = 13.0   # lobe centre distance from axis (overall ~39 mm across)
N       = 5      # number of star points
pitch   = 1.25   # M8 coarse thread pitch
r_min   = 3.35   # internal thread minor radius
r_maj   = 4.05   # internal thread major radius (clears an 8 mm bolt)

# Star grip body: central hub + 5 rounded lobes, concave notches filleted in 2D
pts = [(R_polar * math.cos(2 * math.pi * i / N),
        R_polar * math.sin(2 * math.pi * i / N)) for i in range(N)]
sk = (cq.Sketch()
      .circle(R_hub)
      .push(pts).circle(R_lobe)
      .clean()
      .faces().vertices().fillet(2.5))
body = cq.Workplane("XY").placeSketch(sk).extrude(H)

# Comfort chamfers on top and bottom rims
body = body.faces(">Z").edges().chamfer(1.0)
body = body.faces("<Z").edges().chamfer(1.0)

# Through hole at thread minor diameter
body = body.faces(">Z").workplane().hole(2 * r_min)

# Lead-in chamfer cones at both ends of the hole
body = body.cut(cq.Solid.makeCone(r_min, 4.9, 1.4, cq.Vector(0, 0, H - 1.4)))
body = body.cut(cq.Solid.makeCone(4.9, r_min, 1.4, cq.Vector(0, 0, 0)))

# Real helical thread: sweep a 60-deg V profile along a helix and cut it
h_th = H + 2 * pitch
helix = cq.Wire.makeHelix(pitch, h_th, r_min)
cutter = (cq.Workplane("XZ").center(r_min, 0)
          .polyline([(0, -0.55), (r_maj - r_min, 0), (0, 0.55)])
          .close()
          .sweep(cq.Workplane(obj=helix), isFrenet=True))
body = body.cut(cutter.translate((0, 0, -pitch)))

result = body