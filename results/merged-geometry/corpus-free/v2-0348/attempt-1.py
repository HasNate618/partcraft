import cadquery as cq

# --- dimensions (mm) ---
H     = 100.0   # cup height
R     = 35.0    # outer radius (70 OD)
WALL  = 3.0
BASE  = 4.0

# --- cup body ---
cup = cq.Workplane("XY").circle(R).extrude(H)
inner = (cq.Workplane("XY")
         .workplane(offset=BASE)
         .circle(R - WALL)
         .extrude(H - BASE + 1.0))
cup = cup.cut(inner)

# --- rear hanging hook (25 wide, 40 tall, J shape) ---
# profile drawn in the YZ plane: u -> global Y, v -> global Z
# arm lies over the peg (z 92..100), down-lip drops behind the peg (z 70..100)
hook_pts = [(-33.0, 100.0),
            (-54.0, 100.0),
            (-54.0,  70.0),
            (-46.0,  70.0),
            (-46.0,  92.0),
            (-33.0,  92.0)]

hook = (cq.Workplane("YZ")
        .polyline(hook_pts).close()
        .extrude(25.0)
        .translate((-12.5, 0.0, 0.0)))

result = cup.union(hook)