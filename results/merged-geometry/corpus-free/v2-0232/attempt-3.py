import cadquery as cq

# ---------------------------------------------------------------- dimensions (mm)
SPOUT_OR    = 9.0      # spout outer radius  (18 mm OD)
SPOUT_IR    = 7.0      # spout bore radius   (14 mm ID)
SPOUT_H     = 60.0     # length of straight spout
CONE_TOP_OR = 64.0     # outer radius of cone at rim base
CONE_TOP_IR = 61.5     # bore radius at rim base (123 mm mouth)
CONE_TOP_Z  = 138.0    # height of cone top
RIM_OR      = 66.5     # rolled rim outer radius
RIM_Z       = 140.5    # top of the rim
TAB_T       = 6.0      # hanging-tab thickness (Y)

# ---------------------------------------------------------------- outer body
outer_pts = [
    (0.0, 0.0),
    (SPOUT_OR, 0.0),
    (SPOUT_OR, SPOUT_H),
    (CONE_TOP_OR, CONE_TOP_Z),
    (RIM_OR, RIM_Z),
    (0.0, RIM_Z),
]
outer = (
    cq.Workplane("XZ")
    .polyline(outer_pts)
    .close()
    .revolve(360.0, (0, 0, 0), (0, 1, 0))
)

# ---------------------------------------------------------------- inner cavity
inner_pts = [
    (0.0, -1.0),
    (SPOUT_IR, -1.0),
    (SPOUT_IR, SPOUT_H),
    (CONE_TOP_IR, CONE_TOP_Z),
    (CONE_TOP_IR, RIM_Z + 6.0),
    (0.0, RIM_Z + 6.0),
]
cavity = (
    cq.Workplane("XZ")
    .polyline(inner_pts)
    .close()
    .revolve(360.0, (0, 0, 0), (0, 1, 0))
)

# ---------------------------------------------------------------- hanging tab
# vertical plate in the XZ plane, underside sloped ~39 deg from vertical so that
# it is self supporting; its lower corner is buried in the rim / cone wall.
tab_pts = [
    (61.0, 136.0),
    (61.0, 160.0),
    (78.0, 160.0),
    (78.0, 152.0),
    (RIM_OR, RIM_Z),
]
tab = cq.Workplane("XZ").polyline(tab_pts).close().extrude(TAB_T / 2.0)
tab = tab.union(tab.mirror("XZ"))

hole = cq.Workplane("XZ").center(70.5, 153.0).circle(3.5).extrude(30.0)
hole = hole.union(hole.mirror("XZ"))

# ---------------------------------------------------------------- assemble
result = outer.union(tab).cut(hole).cut(cavity)