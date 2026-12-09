import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 240.0                 # overall width
TH      = math.radians(47.0)    # deck incline from horizontal
tn, cs, sn = math.tan(TH), math.cos(TH), math.sin(TH)

lip_y   = 14.0                  # front wall thickness (also the lip depth)
lip_h   = 48.0                  # front wall total height above desk
deck_z0 = 34.0                  # deck top surface height at the lip inner face
Ls      = 235.0                 # deck length measured along the slope
t_wall  = 6.0                   # side / back wall thickness
t_deck  = 6.0                   # deck thickness

Yb = lip_y + Ls * cs            # back top edge Y  (~174.2)
Zb = deck_z0 + Ls * sn          # back top edge Z  (~205.9)
Yi = Yb - t_wall                # inside face of back wall
vz = t_deck / cs                # vertical offset of the deck underside
Zsf = deck_z0 - vz              # deck underside at the lip
Zcb = Zsf + (Yi - lip_y) * tn   # deck underside at the inside back face

# outer silhouette in the Y-Z plane
outer_pts = [(0.0, 0.0), (Yb, 0.0), (Yb, Zb),
             (lip_y, deck_z0), (lip_y, lip_h), (0.0, lip_h)]
# hollow interior (open at the bottom)
inner_pts = [(lip_y, -2.0), (Yi, -2.0), (Yi, Zcb), (lip_y, Zsf)]


def extrude_profile(pts):
    return cq.Workplane("YZ").polyline(pts).close().extrude(W).translate((-W / 2.0, 0, 0))


result = extrude_profile(outer_pts).cut(extrude_profile(inner_pts))

# ---------------- ventilation slots through the deck ----------------
for x in (-102, -68, -34, 0, 34, 68, 102):
    cutter = (cq.Workplane("XY")
              .box(12, 70, 200, centered=(True, True, False))
              .translate((x, 100.0, 20.0)))
    result = result.cut(cutter)

# ---------------- rear cable pass-through ----------------
cable = (cq.Workplane("XZ", origin=(0, Yi + t_wall / 2.0, 0))
         .center(0, 140.0)
         .slot2D(80, 26)
         .extrude(20, both=True))
result = result.cut(cable)

# ---------------- soften the front vertical corners ----------------
try:
    result = result.edges(cq.selectors.BoxSelector((-W / 2 - 1, -1, -1),
                                                   (-W / 2 + 1, lip_y + 0.5, lip_h + 1))).fillet(4)
    result = result.edges(cq.selectors.BoxSelector((W / 2 - 1, -1, -1),
                                                   (W / 2 + 1, lip_y + 0.5, lip_h + 1))).fillet(4)
except Exception as e:
    pass