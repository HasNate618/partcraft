import cadquery as cq

# --- Parameters (mm) ---
# M3 clearance bore for rail-block bolts
hole_d = 3.4
rh = hole_d / 2.0

# Shoulder spacer: 10 mm flange x 2.5 mm thick, 6 mm body, 3 body lengths (5/10/15 mm)
flange_r = 5.0
flange_t = 2.5
body_r = 3.0
ch = 0.4  # chamfer for printability / deburring

def shoulder_spacer(body_len):
    total = flange_t + body_len
    pts = [
        (rh, 0),
        (flange_r - ch, 0),
        (flange_r, ch),
        (flange_r, flange_t),
        (body_r, flange_t),
        (body_r, total - ch),
        (body_r - ch, total),
        (rh, total),
    ]
    return (
        cq.Workplane("XZ")
        .polyline(pts)
        .close()
        .revolve(360, (0, 0, 0), (0, 0, 1))
    )

# Long sleeve spacer: 8 mm OD x 60 mm long, same 3.4 mm bore
sleeve_r = 4.0
sleeve_L = 60.0
spts = [
    (rh, 0),
    (sleeve_r - ch, 0),
    (sleeve_r, ch),
    (sleeve_r, sleeve_L - ch),
    (sleeve_r - ch, sleeve_L),
    (rh, sleeve_L),
]
sleeve = cq.Workplane("XZ").polyline(spts).close().revolve(360, (0, 0, 0), (0, 0, 1))

# --- Layout: all parts stand on the bed (z=0), flanges down ---
# Spaced so neighbouring flanges overlap 0.5 mm -> one connected solid
sp5 = shoulder_spacer(5.0).translate((0, 0, 0))
sp10 = shoulder_spacer(10.0).translate((9.5, 0, 0))
sp15 = shoulder_spacer(15.0).translate((19.0, 0, 0))
slv = sleeve.translate((27.5, 0, 0))

result = sp5.union(sp10).union(sp15).union(slv)