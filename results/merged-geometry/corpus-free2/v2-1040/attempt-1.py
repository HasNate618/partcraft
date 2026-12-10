import cadquery as cq
from math import cos, sin, pi

# ---------------- parameters (mm) ----------------
pitch       = 1.25            # M8 x 1.25 coarse thread
major_r     = 4.00            # major radius (8 mm dia)
minor_r     = 3.25            # core radius
head_r      = 12.00           # 24 mm knurled head dia
head_h      = 12.00           # head height
shoulder_z  = 15.00           # full shaft diameter starts here
tip_z       = 34.00           # overall length
thread_top  = tip_z - 1.0     # leave a chamfered lead-in at the tip
thread_len  = thread_top - shoulder_z

# ---------------- body: head + conical shoulder + threaded-core shaft ----------
body = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(head_r, 0)                    # flat bottom (print bed)
    .lineTo(head_r, head_h - 1.0)         # head OD
    .lineTo(head_r - 1.0, head_h)         # top chamfer
    .lineTo(6.0, head_h)                  # head top face
    .lineTo(minor_r, shoulder_z)          # conical transition into the shaft
    .lineTo(minor_r, tip_z - 0.6)         # thread core
    .lineTo(minor_r - 0.85, tip_z)        # tip chamfer
    .lineTo(0, tip_z)                     # back down the axis
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---------------- helical thread rib ----------------
helix = cq.Wire.makeHelix(
    pitch, thread_len, (major_r + minor_r) / 2.0, center=(0, 0, shoulder_z)
)

half_root = pitch * 0.29
half_tip  = pitch * 0.06

tprof = (
    cq.Workplane("XZ")
    .moveTo(minor_r - 0.15, shoulder_z - half_root)
    .lineTo(major_r - 0.06, shoulder_z - half_tip)
    .lineTo(major_r - 0.06, shoulder_z + half_tip)
    .lineTo(minor_r - 0.15, shoulder_z + half_root)
    .close()
)

thread = tprof.sweep(cq.Workplane().add(helix), isFrenet=True)

screw = body.union(thread)

# ---------------- grip flutes around the head ----------------
n_flutes  = 14
flute_r   = 2.0
flute_pos = head_r + flute_r - 1.25       # 1.25 mm deep scallops

pts = [
    (flute_pos * cos(2 * pi * i / n_flutes), flute_pos * sin(2 * pi * i / n_flutes))
    for i in range(n_flutes)
]

cutters = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints(pts)
    .circle(flute_r)
    .extrude(head_h + 2.0)
)

result = screw.cut(cutters)