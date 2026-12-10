import cadquery as cq
import math

H = 26.0            # overall height
R = 17.0            # body radius
BORE_R = 3.2        # 6.4 mm shaft bore
BORE_DEPTH = 20.0
SCX, SCZ = 17.75, 5.75   # clamp screw location (x, z)

def ycyl(radius, y0, y1, x, z):
    """Cylinder with axis along Y."""
    h = abs(y1 - y0)
    s = cq.Solid.makeCylinder(radius, h, cq.Vector(x, min(y0, y1), z), cq.Vector(0, 1, 0))
    return cq.Workplane(obj=s)

# ---------------- main body ----------------
body = cq.Workplane("XY").circle(R).extrude(H)
body = body.faces(">Z").edges().chamfer(3.0)      # top break
body = body.faces("<Z").edges().chamfer(1.0)      # bottom break

# ---------------- vertical grip flutes ----------------
pts = [(18.0 * math.cos(2 * math.pi * i / 18.0),
        18.0 * math.sin(2 * math.pi * i / 18.0)) for i in range(18)]
flutes = (cq.Workplane("XY").workplane(offset=-2.0)
          .pushPoints(pts).circle(2.5).extrude(H + 4.0))
body = body.cut(flutes)

# ---------------- clamp ears ----------------
ear_a = cq.Workplane("XY").box(13.5, 5.0, 12.0).translate((16.75, 3.3, 6.0))
ear_b = cq.Workplane("XY").box(13.5, 5.0, 12.0).translate((16.75, -3.3, 6.0))
body = body.union(ear_a).union(ear_b)

# ---------------- shaft bore, lead-in, vent ----------------
body = body.cut(cq.Workplane("XY").workplane(offset=-1.0)
                .circle(BORE_R).extrude(BORE_DEPTH + 1.0))
body = body.cut(cq.Workplane(obj=cq.Solid.makeCone(4.6, BORE_R, 2.0)))
body = body.cut(cq.Workplane("XY").workplane(offset=17.0).circle(1.0).extrude(12.0))

# ---------------- relief slit (C-section) ----------------
body = body.cut(cq.Workplane("XY").box(26.0, 1.6, 30.0).translate((12.0, 0.0, 12.0)))

# ---------------- M3 clamp hardware ----------------
body = body.cut(ycyl(1.7, -7.0, 7.0, SCX, SCZ))          # clearance through both ears
body = body.cut(ycyl(3.2, 3.2, 6.2, SCX, SCZ))           # head counterbore (+Y ear)
nut_pl = cq.Plane(origin=(0, -3.3, 0), xDir=(1, 0, 0), normal=(0, -1, 0))
nut_pocket = (cq.Workplane(nut_pl).center(SCX, SCZ)
              .polygon(6, 6.6).extrude(2.7))             # hex nut trap (-Y ear)
body = body.cut(nut_pocket)

result = body