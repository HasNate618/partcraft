import cadquery as cq

# ---------------- Umbrella stand: wide-based tapered well, 200 mm tall
H       = 200.0    # overall height (printer limit 210)
FOOT_R  = 98.0     # footprint radius (196 mm dia -> stable, fits 210 bed)
BAND_Z  = 6.0      # vertical band at the foot
NECK_R  = 78.0     # radius where the bell flare ends
NECK_Z  = 35.0
TOP_R   = 67.0     # outer radius at the rim (134 mm dia)
IN_R_BOT = 72.0    # interior radius at the floor
IN_R_TOP = 62.0    # interior radius at the rim
FLOOR_Z = 10.0     # interior floor height

profile = [
    (0.0, 0.0),
    (FOOT_R, 0.0),
    (FOOT_R, BAND_Z),
    (NECK_R, NECK_Z),      # bell flare / self-supporting foot
    (TOP_R, H),            # straight tapered body
    (IN_R_TOP, H),         # 5 mm top land
    (IN_R_BOT, FLOOR_Z),   # gentle interior funnel
    (0.0, FLOOR_Z),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
)

# ---------------- raised internal floor: 3 radial fins, water drains between
fin = (
    cq.Workplane("XY")
    .box(75.0, 4.0, 40.0, centered=(False, True, False))
    .translate((-2.0, 0.0, 5.0))
)
fins = fin
for ang in (60.0, 120.0):
    fins = fins.union(fin.rotate((0, 0, 0), (0, 0, 1), ang))

result = body.union(fins)

# ---------------- shallow underside recess: sits flat, recessed contact patch
result = result.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(72.0).extrude(4.0)
)