import cadquery as cq

# Profile in the Y-Z plane (Y = front(-)/back(+) fore-aft, Z = up)
# Monitor top surface assumed at Z = 0, front face at Y = 0, back face at Y = 20 (20 mm bezel)
pts = [
    (24, -25),    # rear leg, outer bottom
    (24, 4),      # rear leg outer face up to bridge top
    (-32, 4),     # bridge / hook arm top surface
    (-32, 22),    # retaining lip, back face
    (-36, 22),    # retaining lip, top
    (-36, 0),     # hook tip front face down to arm underside
    (-22, 0),     # hook arm underside
    (-4, -18),    # 45 deg print gusset
    (-4, -25),    # front leg outer face (over screen)
    (0, -25),     # front leg bottom
    (0, 0),       # front leg inner face up to bridge underside
    (20, 0),      # clamp throat roof (20 mm bezel gap)
    (20, -25),    # rear leg inner face
]

result = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(20, both=True)   # 40 mm wide across the monitor top edge
)