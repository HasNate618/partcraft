import cadquery as cq
from math import cos, sin, pi

pitch       = 1.25
major_r     = 4.00
minor_r     = 3.25
head_r      = 12.00
head_h      = 12.00
shoulder_z  = 15.00
tip_z       = 34.00
thread_top  = tip_z - 1.0
thread_len  = thread_top - shoulder_z

body = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(head_r, 0)
    .lineTo(head_r, head_h - 1.0)
    .lineTo(head_r - 1.0, head_h)
    .lineTo(6.0, head_h)
    .lineTo(minor_r, shoulder_z)
    .lineTo(minor_r, tip_z - 0.6)
    .lineTo(minor_r - 0.85, tip_z)
    .lineTo(0, tip_z)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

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

result = thread