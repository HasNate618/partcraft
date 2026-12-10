import cadquery as cq
import math

PITCH = 1.25
R_MAJ = 4.0
R_MIN = (8.0 - 1.0825 * PITCH) / 2.0
TOTAL_H = 23.0
zc = -0.6
w_top = 0.078
w_bot = 0.547
r_helix = (R_MIN + R_MAJ) / 2.0

helix = cq.Wire.makeHelix(PITCH, TOTAL_H + 0.9, r_helix, cq.Vector(0, 0, zc))
profile = (
    cq.Workplane("XZ")
    .moveTo(R_MIN, zc - w_bot)
    .lineTo(R_MAJ, zc - w_top)
    .lineTo(R_MAJ, zc + w_top)
    .lineTo(R_MIN, zc + w_bot)
    .close()
    .wire()
)
tool = profile.sweep(helix, isFrenet=True)
print("type", type(tool.val()))
print("solids", len(tool.solids().vals()))
print("faces", len(tool.faces().vals()))
result = tool