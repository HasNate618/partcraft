import cadquery as cq

# Under-desk headphone/caddy hook. All dimensions in mm.
# Desk assumption: top surface at z=0, desk thickness ~20 mm (slot gives 22 mm clearance).
# Desk extends in +y; caddy hangs in front of the edge at y<0. Z up.

def b(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box from two corners."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(True, True, False))
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, z0)))

# --- hook over the desk edge -------------------------------------------
back_plate = b(-60, 60, 0, 4, -70, 4)      # plate against desk edge, 120 wide
top_arm    = b(-60, 60, 4, 44, 0, 4)       # rests on desk top
bot_arm    = b(-60, 60, 4, 44, -22, -18)   # under desk (22 mm slot for 20 mm desk)
lip        = b(-60, 60, 40, 44, -26, -18)  # small retaining lip at arm tips

# --- caddy body hanging below -------------------------------------------
shell = b(-60, 60, -66, 0, -70, -10)       # 120 x 66 x 60 box, open top
cavity = b(-57, 57, -63, -3, -67, -9)      # 3 mm walls / floor

result = back_plate.union(top_arm).union(bot_arm).union(lip).union(shell)
result = result.cut(cavity)

# --- compartments --------------------------------------------------------
# left: headphone bay (67 x 60); right split into key-fob pocket and two USB slots
div_x = b(10, 13, -63, -3, -67, -18)       # separates headphone bay from right side
div_y = b(13, 57, -33, -30, -67, -18)      # key fob pocket vs USB area
div_u = b(33, 36, -30, -3, -67, -18)       # splits USB area into two stick slots
result = result.union(div_x).union(div_y).union(div_u)

# --- print-support gussets for the hook arms (6 mm ribs) ------------------
def rib(pts, x0):
    return (cq.Workplane("YZ")
            .polyline(pts).close().extrude(6)
            .translate((x0, 0, 0)))

for x0 in (-45, 39):
    result = result.union(rib([(4, 4), (44, 4), (4, 20)], x0))     # above top arm
    result = result.union(rib([(4, -22), (44, -22), (4, -40)], x0)) # below bottom arm

result = result.clean()