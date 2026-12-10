import cadquery as cq
import math

# ---------------------------------------------------------------- dimensions
flange_d = 40.0      # flange outside diameter
flange_t = 3.0       # flange thickness
stem_d   = 20.0      # stem diameter
stem_h   = 20.0      # stem length
dome_d   = 30.0      # dome base diameter
dome_h   = 12.0      # dome height ("deep")
hole_d   = 4.0       # central screw hole
fil      = 2.0       # blend fillets at the stem junctions

R      = (dome_d**2/4.0 + dome_h**2) / (2.0*dome_h)   # sphere radius of the cap
z_base = flange_t + stem_h                            # dome base plane
z_apex = z_base + dome_h                              # overall height
zc     = z_apex - R                                   # sphere centre height

def arc_pt(cx, cy, r, a_deg):
    a = math.radians(a_deg)
    return (cx + r*math.cos(a), cy + r*math.sin(a))

# fillet: flange top face -> stem wall (concave, centre in the void)
c1 = (stem_d/2.0 + fil, flange_t + fil)
m1 = arc_pt(c1[0], c1[1], fil, 225.0)

# fillet: stem wall -> dome underside (concave)
c2 = (stem_d/2.0 + fil, z_base - fil)
m2 = arc_pt(c2[0], c2[1], fil, 135.0)

# mid point of the spherical dome arc
a0 = math.degrees(math.atan2(z_base - zc, dome_d/2.0))
md = arc_pt(0.0, zc, R, (a0 + 90.0)/2.0)

# ------------------------------------------------------- revolved solid body
profile = (cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(flange_d/2.0, 0.0)                    # flange bottom
    .lineTo(flange_d/2.0, flange_t)               # flange rim
    .lineTo(stem_d/2.0 + fil, flange_t)           # flange top face
    .threePointArc(m1, (stem_d/2.0, flange_t + fil))
    .lineTo(stem_d/2.0, z_base - fil)             # stem wall
    .threePointArc(m2, (stem_d/2.0 + fil, z_base))
    .lineTo(dome_d/2.0, z_base)                   # dome underside ring
    .threePointArc(md, (0.0, z_apex))             # spherical cap
    .close()                                      # back down the axis
)

body = profile.revolve(360.0, (0, 0, 0), (0, 1, 0))

# ---------------------------------------------------------------- screw hole
hole = (cq.Workplane("XY")
        .workplane(offset=-1.0)
        .circle(hole_d/2.0)
        .extrude(z_apex + 2.0))

result = body.cut(hole)