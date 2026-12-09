import cadquery as cq

# ---- overall envelope ----
L, W, H = 140.0, 90.0, 110.0
T = 3.0            # wall / base / front lip thickness
TD = 2.0           # divider thickness
NS = 8             # number of slots
SW = 12.0          # slot width
SD = 60.0          # slot depth (from front face)
LIP = 30.0         # height of the front retaining lip
NW = 15.0          # finger notch width
ND = 15.0          # finger notch depth

# ---- derived ----
array = NS * SW + (NS - 1) * TD          # 110 mm of slots + dividers
x0 = (L - array) / 2.0                   # 15 mm end walls (3 mm wall + 12 mm)
y_slot0 = T                              # slots start behind the 3 mm front lip
y_slot1 = T + SD                         # slot back wall at y = 63

# ---- outer block ----
result = cq.Workplane("XY").box(L, W, H, centered=(False, False, False))

# ---- 8 vertical slot cavities, open at the top ----
for i in range(NS):
    sx = x0 + i * (SW + TD)
    cut = (cq.Workplane("XY")
           .box(SW, SD, H, centered=(False, False, False))
           .translate((sx, y_slot0, T)))
    result = result.cut(cut)

# ---- open the front above the retaining lip ----
front_open = (cq.Workplane("XY")
              .box(L - 2 * T, 4.0, H - LIP, centered=(False, False, False))
              .translate((T, -1.0, LIP)))
result = result.cut(front_open)

# ---- 15 mm finger notch in the front lip (rounded bottom) ----
notch_rect = (cq.Workplane("XY")
              .box(NW, 4.0, ND / 2.0, centered=(False, False, False))
              .translate((L / 2.0 - NW / 2.0, -1.0, LIP - ND / 2.0)))
notch_round = (cq.Workplane("XZ")
               .center(L / 2.0, LIP - ND / 2.0)
               .circle(NW / 2.0)
               .extrude(20.0, both=True))
result = result.cut(notch_rect).cut(notch_round)

result = result.clean()

bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen)
print("valid", result.val().isValid())
print("solids", len(result.solids().vals()))

# vertical section through the middle of the slot zone (y = 30):
# expect 140x110 comb, minus 8 slots 12 wide x 107 tall  -> 5128 mm2
sec_v = result.section(cq.Plane(origin=(0, 30, 0), normal=(0, 1, 0)))
print("section area y=30 :", round(sum(f.Area() for f in sec_v.faces().vals()), 2))

# horizontal section at mid height (z = 50):
# expect 140x90 minus open zone 134x63 plus 7 dividers 2x63 -> 5040 mm2
sec_h = result.section(cq.Plane(origin=(0, 0, 50), normal=(0, 0, 1)))
print("section area z=50 :", round(sum(f.Area() for f in sec_h.faces().vals()), 2))