import math
import cadquery as cq

R_OUT, R_IN, RIM_T = 42.5, 30.5, 5.0
SPOKE_W, SPOKE_T = 6.0, 6.0
R_HUB, HUB_L = 12.0, 20.0
BORE_R, SCREW_R, SCREW_Z = 5.55, 2.1, 14.0
SPOKE_ANGLES = (90.0, 210.0, 330.0)

rim = cq.Workplane("XY").circle(R_OUT).circle(R_IN).extrude(RIM_T).val()
hub = cq.Workplane("XY").circle(R_HUB).extrude(HUB_L).val()

def rect_wire(x, hw, z0, z1):
    pts = [(x, -hw, z0), (x, hw, z0), (x, hw, z1), (x, -hw, z1)]
    return cq.Wire.makePolygon([cq.Vector(*p) for p in pts])

loft = cq.Solid.makeLoft([rect_wire(8.0, 3.0, 0.0, 6.0), rect_wire(28.0, 3.0, 0.0, 5.0)], ruled=True)
tail = cq.Solid.makeBox(8.0, 6.0, 5.0, cq.Vector(24.0, -3.0, 0.0))
spoke = loft.fuse(tail)

info = {}
info["loft_type"] = str(type(loft))
try:
    info["loft_nsolids"] = len(loft.Solids())
except Exception as ex:
    info["loft_nsolids"] = repr(ex)
try:
    info["loft_valid"] = loft.isValid()
except Exception as ex:
    info["loft_valid"] = repr(ex)
info["spoke_type"] = str(type(spoke))
try:
    info["spoke_nsolids"] = len(spoke.Solids())
except Exception as ex:
    info["spoke_nsolids"] = repr(ex)

part = rim.fuse(hub)
for ang in SPOKE_ANGLES:
    part = part.fuse(spoke.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang))
part = part.fuse(cq.Solid.makeBox(6.0, 3.0, 3.0, cq.Vector(33.5, -1.5, RIM_T)))
part = part.cut(cq.Solid.makeCylinder(BORE_R, HUB_L + 2.0, cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1)))
part = part.cut(cq.Solid.makeCylinder(SCREW_R, 12.0, cq.Vector(4.0, 0, SCREW_Z), cq.Vector(1, 0, 0)))

info["part_type"] = str(type(part))
try:
    info["part_nsolids"] = len(part.Solids())
except Exception as ex:
    info["part_nsolids"] = repr(ex)
try:
    info["part_valid"] = part.isValid()
except Exception as ex:
    info["part_valid"] = repr(ex)
try:
    info["part_vol"] = part.Volume()
except Exception as ex:
    info["part_vol"] = repr(ex)
try:
    s = part.solids()
    info["solids_lower_type"] = str(type(s))
    info["solids_lower_len"] = len(s)
    info["solids_lower_0"] = str(type(s[0]))
except Exception as ex:
    info["solids_lower_err"] = repr(ex)

raise ValueError(str(info))