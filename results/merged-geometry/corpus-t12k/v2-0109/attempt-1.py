import cadquery as cq

# ---------------- umbrella stand : tapered round well with raised fin floor
H = 400.0          # overall height
FOOT_R = 78.0      # footprint radius (156 mm dia)
NECK_R = 72.0      # radius where the foot flare ends
NECK_Z = 32.0
RIM_R = 80.0       # outer radius at start of rim
RIM_Z = 385.0
TOP_R = 81.5       # outer radius at top (163 mm dia)
WALL = 5.0
FLOOR_Z = 10.0     # interior floor height (bottom thickness)

profile = [
    (0.0, 0.0),
    (FOOT_R, 0.0),
    (FOOT_R, 6.0),
    (NECK_R, NECK_Z),
    (RIM_R, RIM_Z),
    (TOP_R, H),
    (TOP_R - 5.0, H),        # 76.5 top land
    (75.0, RIM_Z),           # inner rim
    (66.5, FLOOR_Z),         # interior wall (gentle draft)
    (0.0, FLOOR_Z),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
)

# ---------------- internal raised floor: three radial fins (drainage gaps)
fin = (
    cq.Workplane("XY")
    .box(72.0, 4.0, 45.0, centered=(False, True, False))
    .translate((-2.0, 0.0, 5.0))
)
fins = fin
for ang in (60.0, 120.0):
    fins = fins.union(fin.rotate((0, 0, 0), (0, 0, 1), ang))

result = body.union(fins)

# ---------------- shallow underside recess so it sits flat / drains contact
result = result.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(62.0).extrude(3.0)
)