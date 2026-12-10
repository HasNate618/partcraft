import cadquery as cq

# Desk-edge pencil stop: clamps over the edge of a desk and forms a lip
# so pencils cannot roll off.  Desk top sits at z = 0 (outer edge face y = 0).

L        = 120.0   # length along the desk edge (X)
wall     = 6.0     # outer wall / lip thickness (Y)
top_t    = 4.0     # top plate thickness
bot_t    = 4.0     # bottom jaw thickness
gap      = 22.0    # desk thickness accommodation
reach_top= 30.0    # top plate reach inboard from edge face
reach_bot= 16.0    # bottom jaw reach inboard
lip_h    = 16.0    # lip height above desk top surface
ramp_len = 10.0    # lead-in ramp length at inboard toe
ramp_tip = 1.2     # ramp toe thickness
lead     = 3.0     # lead-in chamfer on the bottom jaw

y0    = -wall      # outer face
z_gap = -gap       # desk underside
z_bot = -gap - bot_t

pts = [
    (y0, lip_h),                     # lip top, outer corner
    (0.0, lip_h),                    # lip top, inner corner
    (0.0, top_t),                    # lip inner face down to trough floor
    (reach_top - ramp_len, top_t),   # trough floor, inboard end
    (reach_top, ramp_tip),           # lead-in ramp toe
    (reach_top, 0.0),                # toe drop to desk surface
    (0.0, 0.0),                      # along desk top back to the edge
    (0.0, z_gap),                    # down the desk edge face
    (reach_bot - lead, z_gap),       # along desk underside
    (reach_bot, z_gap - lead),       # jaw lead-in chamfer
    (reach_bot, z_bot),              # jaw end face
    (y0, z_bot),                     # jaw underside to outer face
]

part = cq.Workplane("YZ").polyline(pts).close().extrude(L)
part = part.translate((-L / 2.0, 0, 0))


class LipTopEdges(cq.selectors.Selector):
    """Long edges running along X at the top of the lip."""

    def __init__(self, z, length):
        self.z = z
        self.length = length

    def filter(self, objectList):
        out = []
        for e in objectList:
            bb = e.BoundingBox()
            if (abs(bb.zmin - self.z) < 0.4 and abs(bb.zmax - self.z) < 0.4
                    and bb.xlen > 0.9 * self.length):
                out.append(e)
        return out


part = part.edges(LipTopEdges(lip_h, L)).fillet(2.0)

result = part