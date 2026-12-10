import cadquery as cq

# Over-the-panel jacket hook for a cubicle wall
# Panel top at z=0, panel faces at x = +/-26  (52 mm clear inside)
W = 45.0          # width across the panel top (Y)
H = W / 2.0

def slab(x0, x1, z0, z1):
    """Flat extrusion of a rectangle drawn in the XZ (side) plane."""
    return (cq.Workplane("XZ")
            .center((x0 + x1) / 2.0, (z0 + z1) / 2.0)
            .rect(abs(x1 - x0), abs(z1 - z0))
            .extrude(H, both=True))

def cyl(x, z, r, extra=0.0):
    """Pin through the part, axis along Y."""
    return (cq.Workplane("XZ").center(x, z).circle(r).extrude(H + extra, both=True))

# ---------------- main body ----------------
part = slab(-32, -26, -90, 1)          # back arm (hugs back face of panel)
part = part.union(slab(-32, 32, 0, 8))  # top plate, sits on the panel edge
part = part.union(slab(26, 32, -80, 1))  # front arm (hugs front face)
part = part.union(slab(26, 56, -80, -74))  # horizontal hook arm (bottom tangent to curl)

# ---------------- hook curl (C shape opening toward the panel) ----------------
curl = cyl(56, -59, 21).cut(cyl(56, -59, 15, 2))        # 30 mm throat, 6 mm thick
curl = curl.cut(slab(-40, 54, -130, 10))                 # keep the outer half only
part = part.union(curl)

# ---------------- concave fillets (strength / rounded panel corners) ----------
def fill(x0, x1, z0, z1, cx, cz, r):
    return slab(x0, x1, z0, z1).cut(cyl(cx, cz, r, 1.0))

part = part.union(fill(22, 27, -4, 1, 22, -4, 4))       # front inner corner
part = part.union(fill(-27, -22, -4, 1, -22, -4, 4))    # back inner corner
part = part.union(fill(31, 42, -75, -64, 42, -64, 10))  # hook arm root gusset

# ---------------- rounds on convex corners ----------------
def rnd(x0, x1, z0, z1, cx, cz, r):
    return slab(x0, x1, z0, z1).cut(cyl(cx, cz, r, 1.0))

part = part.cut(rnd(28, 33, 4, 9, 28, 4, 4))         # top-front outer corner
part = part.cut(rnd(-33, -28, 4, 9, -28, 4, 4))      # top-back outer corner
part = part.cut(rnd(-26, -22.5, -90.6, -87, -23, -87, 3))  # back arm tip

result = part

# sanity: report bbox
bb = result.val().BoundingBox()
print("bbox X %.1f..%.1f  Y %.1f..%.1f  Z %.1f..%.1f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))