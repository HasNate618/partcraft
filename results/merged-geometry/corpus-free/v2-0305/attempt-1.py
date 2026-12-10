import cadquery as cq

# ---------------- parameters (mm) ----------------
MOUTH_R      = 65.0     # outer radius at the mouth  (130 dia)
RIM_H        = 6.0      # straight skirt at the mouth (stiffening + bed contact)
CONE_TOP_Z   = 108.0    # cone meets the spout
TIP_Z        = 140.0    # overall height
SPOUT_R      = 14.5     # spout outer radius at its base (29 dia)
SPOUT_TIP_R  = 14.0     # slight lead-in taper at the tip
WALL         = 2.4      # wall thickness
IN_MOUTH_R   = 62.4     # inner radius at the mouth
IN_CONE_R    = 11.9     # inner radius where the cone meets the spout
IN_TIP_R     = 11.6

# closed cross-section, drawn as (radius, height) and revolved about Z
pts = [
    (MOUTH_R,      0.0),        # mouth outer, bottom edge (on the bed)
    (MOUTH_R,      RIM_H),      # top of the straight skirt
    (SPOUT_R,      CONE_TOP_Z), # cone outer
    (SPOUT_TIP_R,  138.5),      # spout outer
    (13.2,         TIP_Z),      # 45-deg lead-in chamfer at the tip
    (IN_TIP_R,     TIP_Z),      # spout bore
    (IN_CONE_R,    CONE_TOP_Z),
    (IN_MOUTH_R,   RIM_H),      # inner cone
    (IN_MOUTH_R,   0.0),        # mouth inner, bottom edge
]

funnel = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- hanging eye ----------------
# bridge: stays at r >= 62.5 so it never intrudes into the funnel bore
bridge = cq.Workplane("XY").box(15, 9, 4).translate((70, 0, 2))
eye    = cq.Workplane("XY").moveTo(78, 0).circle(9.5).extrude(4)
hole   = cq.Workplane("XY").moveTo(78, 0).circle(4.2).extrude(8)

funnel = funnel.union(bridge).union(eye).cut(hole)

result = funnel