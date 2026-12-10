import cadquery as cq

# --- dimensions (mm) ---
BAR_L   = 100.0   # bar length (X)
BAR_T   = 6.0     # bar thickness (Y)
BAR_H   = 35.0    # bar height above the base
BASE_L  = 100.0   # base length (X)
BASE_W  = 40.0    # base width  (Y)
BASE_T  = 8.0     # base thickness (Z)
SLOT_W  = 9.0     # slot width
SLOT_D  = 20.0    # slot depth (from top of bar)
PITCH   = 22.0    # slot pitch
R       = 3.0     # slot bottom fillet radius

TOP_Z = BASE_T + BAR_H

# --- base plate: 100 x 40 x 8, rounded corners ---
base = cq.Workplane("XY").box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))
base = base.edges("|Z").fillet(5.0)

# --- vertical bar standing on the base, centred in Y ---
bar = (cq.Workplane("XY")
       .workplane(offset=BASE_T)
       .box(BAR_L, BAR_T, BAR_H, centered=(True, True, False)))

holder = base.union(bar)


def slot_cutter(cx):
    """9 mm wide slot, SLOT_D deep, rounded bottom, cut from the top of the bar."""
    hw = SLOT_W / 2.0
    d = SLOT_D
    k = R - R * 0.70710678   # horizontal offset of the 45-degree arc mid point
    m = d - k                # depth of the arc mid point
    return (cq.Workplane("XZ", origin=(cx, 0, TOP_Z))
            .moveTo(-hw, 2.0)                       # 2 mm overshoot above the bar top
            .lineTo(-hw, -(d - R))
            .threePointArc((-hw + k, -m), (-hw + R, -d))
            .lineTo(hw - R, -d)
            .threePointArc((hw - k, -m), (hw, -(d - R)))
            .lineTo(hw, 2.0)
            .close()
            .extrude(BAR_T * 2.0, both=True))


# --- four slots on 22 mm pitch, centred on the bar ---
for i in range(4):
    cx = (i - 1.5) * PITCH
    holder = holder.cut(slot_cutter(cx))

result = holder