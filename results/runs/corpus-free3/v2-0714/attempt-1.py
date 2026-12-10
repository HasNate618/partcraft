import cadquery as cq
import math

# ---------------- main C-clamp body (profile in XZ, extruded in Y) ----------------
# Desk edge is at x = 0, desk top at z = 0 (desk body x<0, z<0).
# Top plate sits on the desk and overhangs 10 mm past the edge; the lower jaw
# forms a self-locking wedge so the clip grips desk tops from ~18 to ~26 mm.
pts = [
    (-50.00,   5.00),   # A top plate, inner top corner
    (  8.50,   5.00),   # B top face, outer
    ( 10.00,   3.50),   # C 45deg chamfered lip for the cable to run over
    ( 10.00,   0.00),   # D outer bottom of the overhang
    (  5.00,   0.00),   # E underside of overhang / outer face of spine
    (  5.00, -19.08),   # F down the outer face of the spine
    (-46.00, -28.50),   # G lower jaw underside at tip (10.5 deg wedge)
    (-46.00, -26.00),   # H lower jaw tip face
    (  0.00, -17.50),   # I lower jaw top surface -> spine inner face
    (  0.00,   0.00),   # J spine inner face up to desk top
    (-50.00,   0.00),   # K top plate underside, inner
]

body = (cq.Workplane("XZ")
        .polyline(pts).close()
        .extrude(11.0, both=True))

# ---------------- snap-in cable groove (dovetail, printable overhang) ----------------
# 3.1 mm opening -> 3.7 mm at the floor, 2.6 mm deep: a ~3.5 mm cable is captured.
groove = (cq.Workplane("YZ", origin=(-40.0, 0.0, 0.0))
          .polyline([(-1.55, 5.60), (1.55, 5.60), (1.85, 2.40), (-1.85, 2.40)])
          .close()
          .extrude(52.0))

# ---------------- grip ribs on the lower jaw ----------------
slope = 8.5 / 46.0
ang = -math.degrees(math.atan(slope))
ribs = None
for x in (-12.0, -24.0, -36.0):
    zt = -17.5 + slope * x
    r = (cq.Workplane("XY").box(1.4, 21.6, 0.9)
         .rotate((0, 0, 0), (0, 1, 0), ang)
         .translate((x, 0.0, zt + 0.25)))
    ribs = r if ribs is None else ribs.union(r)

result = body.union(ribs).cut(groove)