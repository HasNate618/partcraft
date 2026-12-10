import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
H       = 24.0    # height along the post axis (also print height)
post_r  = 20.0    # round post radius (O40 post)
ring_w  = 6.0     # wall thickness around the post
ring_r  = post_r + ring_w          # 26

pipe_r  = 10.0    # pipe radius (O20 pipe)
px      = 34.0    # pipe axis offset from post axis
hub_r   = 19.0    # outer radius of the pipe cradle
theta   = 72.0    # half angle of the open mouth of the cradle

ear_x0, ear_x1 = 35.0, 50.0        # clamping ears, forward reach
ear_y0, ear_y1 = 9.25, 18.8        # ear inner / outer faces (mouth = 18.5)
bolt_r  = 2.75                     # M5 clearance hole
bolt_x  = 45.0
bolt_z  = H / 2.0
bolt_y  = (ear_y0 + ear_y1) / 2.0

def cutter(wp):
    """extrude a profile beyond the part so cut faces never coincide"""
    return wp.extrude(H + 4).translate((0, 0, -2))

# ---------------- post ring ----------------
ring = cq.Workplane("XY").circle(ring_r).extrude(H)

# ---------------- pipe cradle (annulus with a front mouth) ----------------
cradle = cq.Workplane("XY").center(px, 0).circle(hub_r).extrude(H)
c = math.cos(math.radians(theta)) * 200.0
s = math.sin(math.radians(theta)) * 200.0
mouth = cutter(
    cq.Workplane("XY").polyline([(px, 0), (px + c, s), (px + c, -s)]).close()
)
cradle = cradle.cut(mouth)

part = ring.union(cradle)

# ---------------- clamping ears ----------------
for sign in (1.0, -1.0):
    ear = (
        cq.Workplane("XY")
        .center((ear_x0 + ear_x1) / 2.0, sign * (ear_y0 + ear_y1) / 2.0)
        .rect(ear_x1 - ear_x0, ear_y1 - ear_y0)
        .extrude(H)
    )
    part = part.union(ear)

# ---------------- bores ----------------
part = part.cut(cutter(cq.Workplane("XY").circle(post_r)))
part = part.cut(cutter(cq.Workplane("XY").center(px, 0).circle(pipe_r)))

# ---------------- clamping bolt hole (through both ears, along Y) ----------------
bolt = (
    cq.Workplane("XY")
    .center(bolt_x, 0)
    .circle(bolt_r)
    .extrude(60, both=True)
    .rotate((0, 0, 0), (1, 0, 0), 90)
    .translate((0, 0, bolt_z))
)
part = part.cut(bolt)

# ---------------- lead-in chamfers on top / bottom faces ----------------
part = part.faces(">Z").chamfer(0.8)
part = part.faces("<Z").chamfer(0.8)

result = part