import cadquery as cq

# Wall register deflector, nominal register face 250 x 100 mm, frame flange ~1.2 mm thick,
# flange depth ~12 mm. Deflector plate tilts 30 deg from vertical so airflow is pushed up.

def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

# ---- side clip (right side), C-channel gripping the register side flange ----
# channel opens forward (+Z), lips grip the ~1.2 mm flange with 0.6 mm interference ribs
def clip_right(yc):
    h = 11.0  # half height of clip (22 mm tall)
    web   = box(123.0, 127.2, yc - h, yc + h, -14.0, -12.0)   # back web
    fjaw  = box(125.7, 127.2, yc - h, yc + h, -12.0,   1.0)   # front jaw
    bjaw  = box(123.0, 124.3, yc - h, yc + h, -12.0,   1.0)   # back jaw
    ribf  = box(125.3, 125.7, yc - h, yc + h,  -1.5,   1.5)   # grip rib, front jaw
    ribb  = box(124.3, 124.7, yc - h, yc + h,  -1.5,   1.5)   # grip rib, back jaw
    return web.union(fjaw).union(bjaw).union(ribf).union(ribb)

clipR1 = clip_right(32.0)
clipR2 = clip_right(-32.0)
clipL1 = clipR1.mirror("YZ")
clipL2 = clipR2.mirror("YZ")

# ---- deflector plate: 250 wide x 104 tall x 3 thick, tilted 30 deg, bottom edge at y=-45, z=8 ----
plate = (cq.Workplane("XY")
         .box(250, 104, 3)
         .rotate((0, 0, 0), (1, 0, 0), 30)
         .translate((0, 0.03, 34.0)))

# ---- upturned lip at top edge, angled 35 deg further, guides air toward ceiling ----
lip = (cq.Workplane("XY")
       .box(250, 16, 3)
       .rotate((0, 0, 0), (1, 0, 0), 65)
       .translate((0, 48.38, 67.25)))

# ---- side wings tying the tilted plate edges back to the clips ----
wing_pts = [(-45, -1), (-45, 8), (45, 60), (45, -1)]
wingR = (cq.Workplane("YZ")
         .polyline(wing_pts).close()
         .extrude(1.4)
         .translate((123.0, 0, 0)))
wingL = wingR.mirror("YZ")

result = (plate.union(lip)
          .union(wingR).union(wingL)
          .union(clipR1).union(clipR2)
          .union(clipL1).union(clipL2))

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)