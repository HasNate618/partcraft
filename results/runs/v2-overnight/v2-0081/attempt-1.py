import cadquery as cq

# Chunky L bracket for a floating shelf, with a central diagonal brace.
# Wall plate: 60 wide x 80 tall x 12 thick (against wall at y=0)
# Shelf plate: 60 wide x 80 deep x 12 thick (top at z=80)
# Diagonal brace: 12 thick rib, 45-degree hypotenuse, centered on the bracket
W  = 60.0   # bracket width (X)
H  = 80.0   # vertical plate height (Z)
D  = 80.0   # horizontal plate depth (Y)
T  = 12.0   # plate thickness
BR = 12.0   # brace thickness
X0 = (W - BR) / 2.0  # brace centered: x 24..36

# --- main L body ---
vertical = cq.Workplane("XY").box(W, T, H, centered=False)
horizontal = cq.Workplane("XY").box(W, D, T, centered=False).translate((0, 0, H - T))
brace = (
    cq.Workplane("YZ", origin=(X0, 0, 0))
    .polyline([(T, T), (T, H - T), (D - 12, H - T)])
    .close()
    .extrude(BR)
)
result = vertical.union(horizontal).union(brace)

# --- countersunk screw holes ---
# Wall screws (through vertical plate, heads on front face y = T)
wall_pts = [(15, 16), (45, 16), (15, 54), (45, 54)]
for (x, z) in wall_pts:
    cyl = cq.Workplane("XZ", origin=(x, T + 1, z)).circle(2.5).extrude(T + 2)
    cs  = cq.Solid.makeCone(5.0, 2.5, 2.5, cq.Vector(x, T, z), cq.Vector(0, -1, 0))
    result = result.cut(cyl).cut(cs)

# Shelf screws (through horizontal plate, heads on top face z = H)
shelf_pts = [(15, 48), (45, 48), (15, 70), (45, 70)]
for (x, y) in shelf_pts:
    cyl = cq.Workplane("XY", origin=(x, y, H + 1)).circle(2.5).extrude(-(T + 2))
    cs  = cq.Solid.makeCone(5.0, 2.5, 2.5, cq.Vector(x, y, H), cq.Vector(0, 0, -1))
    result = result.cut(cyl).cut(cs)

print(result.val().isValid())