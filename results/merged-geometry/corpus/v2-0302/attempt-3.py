import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
N        = 12      # number of facets
H        = 78.0    # overall height
D_BOT    = 64.0    # outer diameter at the base (across facet vertices)
D_TOP    = 82.0    # outer diameter just below the rim flare
D_RIM    = 84.5    # outer diameter at the rim
RIM_Z    = 72.0    # height where the rim flare starts
WALL     = 4.0     # wall thickness
FLOOR_Z  = 8.0     # top of the interior floor
RECESS_R = 19.0    # integrated drip saucer radius (underside pocket)
RECESS_H = 3.2     # drip saucer depth
DRAIN_R  = 5.0     # central drainage hole radius

def outer_dia(z):
    if z <= RIM_Z:
        return D_BOT + (D_TOP - D_BOT) * z / H
    return D_TOP + (D_RIM - D_TOP) * (z - RIM_Z) / (H - RIM_Z)

def cavity_dia(z):
    # straight taper, offset inward by WALL from the main body slope
    r = D_BOT / 2.0 + (D_TOP - D_BOT) / 2.0 * z / H - WALL
    return 2.0 * r

# outer shell: tapered 12-sided body with a small flared rim
body = (cq.Workplane("XY")
        .polygon(N, D_BOT)
        .workplane(offset=RIM_Z).polygon(N, outer_dia(RIM_Z))
        .workplane(offset=H - RIM_Z).polygon(N, D_RIM)
        .loft(ruled=True))

body = body.faces("<Z").edges().chamfer(1.5)          # base bevel

# interior cavity
CAV_TOP = 100.0
cavity = (cq.Workplane("XY")
          .workplane(offset=FLOOR_Z).polygon(N, cavity_dia(FLOOR_Z))
          .workplane(offset=CAV_TOP - FLOOR_Z).polygon(N, cavity_dia(CAV_TOP))
          .loft(ruled=True))

pot = body.cut(cavity)
pot = pot.faces(">Z").edges().chamfer(1.0)            # soften the lip

# underside pocket (integrated saucer) + drainage
pocket = (cq.Workplane("XY").circle(RECESS_R)
          .extrude(RECESS_H + 1.0).translate((0, 0, -1.0)))
drain = (cq.Workplane("XY").circle(DRAIN_R)
         .extrude(FLOOR_Z + 6.0).translate((0, 0, -1.0)))
vents = (cq.Workplane("XY")
         .pushPoints([(13.0 * math.cos(math.radians(a)), 13.0 * math.sin(math.radians(a)))
                      for a in range(0, 360, 90)])
         .circle(2.2).extrude(FLOOR_Z + 6.0).translate((0, 0, -1.0)))

cutters = pocket.union(drain).union(vents)
result = pot.cut(cutters)

print("valid:", result.val().isValid())
print("volume (cm3):", round(result.val().Volume() / 1000.0, 2))
print("solids:", len(result.solids().vals()))