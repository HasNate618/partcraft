import cadquery as cq
import math

# ---- parameters (mm) ----
D          = 95.0   # coaster diameter
T          = 4.0    # thickness
recess_d   = 88.0   # condensation recess diameter
recess_h   = 1.2    # recess depth
lip_h      = 2.0    # locating lip height on underside
lip_base_d = 87.8   # lip base dia (snug fit inside the 88 mm recess)
lip_top_d  = 70.0   # lip tip dia (flat tip rests on recess floor when stacked)
cham       = 0.8    # outer edge chamfer
tex_h      = 0.6    # honeycomb ridge height
tex_d      = 86.0   # texture patch diameter (inside the recess)
R          = 3.0    # hex cell circumradius
delta      = 0.5    # cell shrink -> ~0.87 mm wall between cells

# base disc with chamfered outer rims (top and bottom)
body = cq.Workplane("XY").circle(D / 2).extrude(T)
body = body.edges("%CIRCLE").chamfer(cham)

# condensation recess in the top face
body = body.faces(">Z").workplane().circle(recess_d / 2).cutBlind(-recess_h)

# conical locating lip on the underside (frustum pointing down);
# when stacked, the lip enters the recess below and centres the coasters
lip = (cq.Workplane("XY")
       .circle(lip_base_d / 2)
       .workplane(offset=-lip_h)
       .circle(lip_top_d / 2)
       .loft())
body = body.union(lip)

# honeycomb texture: hexagonal ridge walls 0.6 mm tall on the recess floor
floor_z = T - recess_h
r_h = R - delta
tex = cq.Workplane("XY", origin=(0, 0, floor_z)).circle(tex_d / 2).extrude(tex_h)

hex_prisms = []
nx = int(tex_d / (1.5 * R)) + 2
ny = int(tex_d / (math.sqrt(3) * R)) + 2
for i in range(-nx, nx + 1):
    for j in range(-ny, ny + 1):
        cx = i * 1.5 * R
        cy = j * math.sqrt(3) * R + (math.sqrt(3) * R / 2 if i % 2 else 0.0)
        if math.hypot(cx, cy) <= tex_d / 2 - r_h - 1.0:
            pts = [(cx + r_h * math.cos(math.radians(a)),
                    cy + r_h * math.sin(math.radians(a)))
                   for a in range(30, 390, 60)]
            hex_prisms.append(
                cq.Workplane("XY", origin=(0, 0, floor_z - 0.5))
                .polyline(pts).close().extrude(tex_h + 1.0).val())
holes = cq.Compound.makeCompound(hex_prisms)
tex = tex.cut(cq.Workplane(obj=holes))
body = body.union(tex)

result = body