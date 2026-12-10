import cadquery as cq
# diagnostic: same ramp scaled down in length to fit a 250x210x210 bed
L, W = 240.0, 150.0
z0, z1 = 5.0, 80.0
slope = (z1 - z0) / L
rail_t, rail_h = 4.0, 20.0
rib_h, rib_w, pitch = 2.0, 6.0, 15.0
embed = 1.5
def zt(x):
    return z0 + slope * x
pieces = []
body = (cq.Workplane("XZ").polyline([(0, 0), (L, 0), (L, z1), (0, z0)]).close()
        .extrude(W).translate((0, W / 2.0, 0)))
pieces.append(body.val())
for t in (-(W / 2.0 - rail_t), W / 2.0):
    rail = (cq.Workplane("XZ").polyline([(0, 0), (L, 0), (L, z1 + rail_h), (0, z0 + rail_h)]).close()
            .extrude(rail_t).translate((0, t, 0)))
    pieces.append(rail.val())
half = W / 2.0 - rail_t + 0.5
span = 2.0 * half
x = 8.0
while x <= L - rib_w - 1.0:
    zb, ze = zt(x), zt(x + rib_w)
    rib = (cq.Workplane("XZ").polyline([(x, zb - embed), (x + rib_w, ze - embed),
                                        (x + rib_w, ze + rib_h), (x, zb + rib_h)]).close()
           .extrude(span).translate((0, half, 0)))
    pieces.append(rib.val())
    x += pitch
fused = pieces[0].fuse(*pieces[1:]).clean()
sols = fused.Solids()
result = sols[0] if len(sols) == 1 else fused