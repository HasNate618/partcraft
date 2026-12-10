import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W = 300.0, 150.0          # ramp length / overall width
z0, z1 = 5.0, 80.0           # surface height at low / high end
slope = (z1 - z0) / L        # 0.25  -> ~14 deg incline

rail_t, rail_h = 4.0, 20.0   # side rail wall thickness / height above deck
rib_h, rib_w, pitch = 2.0, 6.0, 15.0   # 2 mm step texture, pitch along length
embed = 1.5                  # sink features into the body for clean booleans


def zt(x):
    """Deck height at station x."""
    return z0 + slope * x


pieces = []

# ---------------- main wedge body ----------------
body = (cq.Workplane("XZ")
        .polyline([(0, 0), (L, 0), (L, z1), (0, z0)]).close()
        .extrude(W).translate((0, W / 2.0, 0)))
pieces.append(body.val())

# ---------------- side rails (4 mm walls, 20 mm above deck) ----------------
for t in (-(W / 2.0 - rail_t), W / 2.0):
    rail = (cq.Workplane("XZ")
            .polyline([(0, 0), (L, 0), (L, z1 + rail_h), (0, z0 + rail_h)]).close()
            .extrude(rail_t).translate((0, t, 0)))
    pieces.append(rail.val())

# ---------------- 2 mm step / grip texture between the rails ----------------
half = W / 2.0 - rail_t + 0.5      # 71.5 : 0.5 mm bite into each rail
span = 2.0 * half

x = 8.0
while x <= L - rib_w - 1.0:
    zb, ze = zt(x), zt(x + rib_w)
    rib = (cq.Workplane("XZ")
           .polyline([(x, zb - embed), (x + rib_w, ze - embed),
                      (x + rib_w, ze + rib_h), (x, zb + rib_h)]).close()
           .extrude(span).translate((0, half, 0)))
    pieces.append(rib.val())
    x += pitch

# ---------------- fuse to one solid ----------------
fused = pieces[0].fuse(*pieces[1:]).clean()
sols = fused.Solids()
result = sols[0] if len(sols) == 1 else fused