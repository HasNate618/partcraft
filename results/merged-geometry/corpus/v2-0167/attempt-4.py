import cadquery as cq

# ---- parameters (mm) -------------------------------------------------------
RING_OD   = 260.0   # outer diameter of the 4 mm wall band
LIP_ID    = 230.0   # inner diameter at the top lip opening
WALL_T    = 4.0     # wall thickness
HEIGHT    = 22.0    # overall wall height
LIP_T     = 6.0     # continuous lip thickness at the top edge
FLANGE_T  = 5.0     # base flange thickness
FLANGE_E  = 15.0    # flange extension outward from the ring OD
SLOT_W    = 8.0     # bag-tuck slot width (circumferential)
SLOT_Z0   = 5.0     # slot bottom  (sits on flange top face)
SLOT_Z1   = 16.0    # slot top     (under the lip)
N_SLOTS   = 4

r_out     = RING_OD / 2.0            # 130  outer radius of band
r_band_in = r_out - WALL_T           # 126  inner radius of band
r_lip     = LIP_ID / 2.0             # 115  lip opening radius
r_flange  = r_out + FLANGE_E         # 145  flange outer radius
z_lip     = HEIGHT - LIP_T           # 16   lip underside

# ---- revolved body ---------------------------------------------------------
profile = [
    (r_lip,     HEIGHT),   # lip inner edge, top
    (r_out,     HEIGHT),   # top outer corner
    (r_out,     FLANGE_T), # band outer surface down to flange
    (r_flange,  FLANGE_T), # flange top face outward
    (r_flange,  0.0),      # flange outer edge down to base
    (r_band_in, 0.0),      # flange underside inward
    (r_band_in, z_lip),    # band inner surface up under the lip
    (r_lip,     z_lip),    # lip underside inward -> close() back to start
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, (0, 0, 0), (0, 0, 1))
)

# ---- four bag-tuck slots through the wall (lip stays continuous) -----------
slot_len = 11.0                                   # radial depth of cutter
slot_cx  = (r_band_in - 2.0) + slot_len / 2.0     # cutter centre in X

tool = (
    cq.Workplane("XY")
    .pushPoints([(slot_cx, 0), (0, slot_cx), (-slot_cx, 0), (0, -slot_cx)])
    .rect(slot_len, SLOT_W)
    .extrude(SLOT_Z1 - SLOT_Z0)
    .translate((0, 0, SLOT_Z0))
)

try:
    ring = body.cut(tool)
except Exception:                                 # fall back to raw boolean
    ring = body.cut(tool, clean=False)

solids = ring.solids().vals()
if len(solids) > 1:                               # weld touching fragments
    ring = cq.Workplane(obj=solids[0].fuse(*solids[1:]))

result = ring