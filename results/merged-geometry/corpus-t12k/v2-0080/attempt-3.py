import cadquery as cq

# ---------------------------------------------------------------
# Monitor-top headphone hook
#   Z = 0 is the monitor's top surface, Y = 0 the screen face,
#   Y = +20 the back face of a 20 mm bezel, -Y is "forward".
# ---------------------------------------------------------------
pts = [
    (24, -25),    # rear jaw, outer bottom
    (24, 4),      # rear jaw outer face up to the bridge top
    (-32, 4),     # bridge / hook arm top surface
    (-32, 22),    # retaining lip, back face
    (-36, 22),    # retaining lip, top
    (-36, 0),     # hook tip front face down to the arm underside
    (-22, 0),     # hook arm underside
    (-4, -18),    # 45 deg print gusset under the arm
    (-4, -25),    # front jaw outer face (over the screen)
    (-1.5, -25),  # lead-in chamfer, front jaw
    (0, -23.5),
    (0, 0),       # front jaw inner face up to the throat roof
    (20, 0),      # throat roof: 20 mm bezel gap
    (20, -23.5),  # rear jaw inner face
    (21.5, -25),  # lead-in chamfer, rear jaw
]

body = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(20, both=True)      # 40 mm wide along the monitor top edge
)

# cove where the headband rests, and soft edges on the hook lip / tip
body = body.edges(cq.selectors.BoxSelector((-21, -33, 3), (21, -31, 5))).fillet(3.0)
body = body.edges(cq.selectors.BoxSelector((-21, -33, 21), (21, -31, 23))).fillet(1.5)
body = body.edges(cq.selectors.BoxSelector((-21, -37, 21), (21, -35, 23))).fillet(1.5)
body = body.edges(cq.selectors.BoxSelector((-21, -37, -1), (21, -35, 1))).fillet(1.5)
# strengthen / soften the gusset junctions
body = body.edges(cq.selectors.BoxSelector((-21, -5, -19), (21, -3, -17))).fillet(4.0)
body = body.edges(cq.selectors.BoxSelector((-21, -23, -1), (21, -21, 1))).fillet(2.0)

result = body