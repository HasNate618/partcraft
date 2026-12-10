import cadquery as cq

# ---- dimensions (mm) ----
H         = 24.0   # overall height
FLANGE_D  = 40.0   # flange diameter (bearing area on the frame)
FLANGE_T  = 4.0    # flange thickness
BODY_D    = 30.0   # body diameter (chunky)
HOLE_D    = 9.0    # M8 clearance hole
CB_D      = 17.0   # counterbore for washer / bolt head
CB_DEPTH  = 6.0    # counterbore depth
C_BOT     = 1.0    # bottom chamfer
C_FL      = 1.0    # flange top chamfer
C_TOP     = 1.5    # body top chamfer
R_ROOT    = 2.0    # 45 deg gusset where body meets flange

# ---- revolved body profile (XZ plane, about Z) ----
pts = [
    (0.0, 0.0),
    (FLANGE_D/2 - C_BOT, 0.0),
    (FLANGE_D/2, C_BOT),
    (FLANGE_D/2, FLANGE_T - C_FL),
    (FLANGE_D/2 - C_FL, FLANGE_T),
    (BODY_D/2 + R_ROOT, FLANGE_T),
    (BODY_D/2, FLANGE_T + R_ROOT),
    (BODY_D/2, H - C_TOP),
    (BODY_D/2 - C_TOP, H),
    (0.0, H),
]

solid = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---- root fillet where the body meets the flange ----
solid = (
    solid.edges("|Z")
    .filter(
        lambda e: abs(e.Center().z - FLANGE_T) < 1e-6
        and abs(e.Length() - 3.141592653589793 * BODY_D) < 0.2
    )
    .fillet(1.5)
)

# ---- through hole ----
solid = solid.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(HOLE_D/2).extrude(H + 2.0)
)

# ---- washer / bolt-head counterbore from the top ----
solid = solid.cut(
    cq.Workplane("XY").workplane(offset=H - CB_DEPTH)
    .circle(CB_D/2).extrude(CB_DEPTH + 1.0)
)

# ---- 45 deg lead-in chamfer at the counterbore mouth ----
cb_ch = cq.Solid.makeCone(
    CB_D/2, CB_D/2 + 1.0, 1.0, cq.Vector(0, 0, H - 1.0), cq.Vector(0, 0, 1)
)
solid = solid.cut(cq.Workplane(obj=cb_ch))

# ---- 45 deg countersink lead-in on the bottom face ----
bolt_cs = cq.Solid.makeCone(
    HOLE_D/2 + 1.0, HOLE_D/2, 1.0, cq.Vector(0, 0, 0.0), cq.Vector(0, 0, 1)
)
solid = solid.cut(cq.Workplane(obj=bolt_cs))

result = solid