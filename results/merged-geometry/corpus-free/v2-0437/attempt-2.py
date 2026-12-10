import cadquery as cq
import math

# ---- parameters (mm) ----
W      = 110.0   # width of the stand (X)
D      = 50.0    # depth of the base footprint (Y)
t      = 6.0     # base plate thickness
lip_t  = 8.0     # front lip wall thickness
lip_h  = 18.0    # front lip height above base top
slot   = 13.0    # clear gap in front of the backrest at base level
back_t = 8.0     # backrest thickness (measured perpendicular)
back_h = 90.0    # backrest height above base top
ang    = 22.0    # recline angle, degrees from vertical

a  = math.radians(ang)
tn = math.tan(a)
cs = math.cos(a)

y0   = lip_t + slot            # backrest front face at base level
yfb  = y0 + back_h * tn        # backrest front face at top
ybb  = y0 + back_t / cs        # backrest back face at base level
ybbt = ybb + back_h * tn       # backrest back face at top
ztop = t + back_h

pts = [
    (0.0,   0.0),
    (D,     0.0),
    (D,     t),
    (ybb,   t),
    (ybbt,  ztop),
    (yfb,   ztop),
    (y0,    t),
    (lip_t, t),
    (lip_t, t + lip_h),
    (0.0,   t + lip_h),
]

stand = (
    cq.Workplane("YZ")
      .polyline(pts)
      .close()
      .extrude(W / 2.0, both=True)
      .edges(cq.selectors.BoxSelector((-W, -1.0, t + lip_h - 0.5),
                                      ( W,  lip_t + 1.0, t + lip_h + 0.5)))
      .fillet(2.5)
      .edges(cq.selectors.BoxSelector((-W, yfb - 1.0, ztop - 0.5),
                                      ( W, ybbt + 1.0, ztop + 0.5)))
      .fillet(3.0)
)

# charging-cable relief notch in the middle of the front lip
notch_w = 16.0
notch = (
    cq.Workplane("XY")
      .box(notch_w, lip_t + 4.0, 40.0)
      .translate((0.0, lip_t / 2.0 - 2.0, t + lip_h - 6.0 + 20.0))
)
stand = stand.cut(notch)

result = stand