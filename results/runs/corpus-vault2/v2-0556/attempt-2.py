import cadquery as cq
import math

# ---- parameters (mm) ----
W        = 320.0   # overall width
D        = 140.0   # base depth
BASE_T   = 8.0     # base plate thickness
WALL     = 5.0     # sheet / wall thickness
BACK_H   = 240.0   # overall height of the back
ANG_DEG  = 68.0    # back panel angle measured from the horizontal
TAB_W    = 20.0    # thumb tab width
TAB_H    = 20.0    # thumb tab height
TAB_CX   = 90.0    # thumb tab centre offset from the mid-line
PANEL_Y0 = 15.0    # back panel front face position at base-top level

a = math.radians(ANG_DEG)
tan_a = math.tan(a)
sin_a = math.sin(a)

z_bot = BASE_T - 3.0                       # panel sunk 3 mm into the base (robust union)
run   = (BACK_H - z_bot) / tan_a           # horizontal run of the inclined panel
y0    = PANEL_Y0 - (BASE_T - z_bot) / tan_a
thick = WALL / sin_a                       # horizontal offset giving a true 5 mm wall

# ---- base plate ----
base = cq.Workplane("XY").box(W, D, BASE_T, centered=(True, False, False))

# ---- inclined back panel (5 mm wall, 68 deg from horizontal, top at 240 mm) ----
prof = [(y0, z_bot),
        (y0 + thick, z_bot),
        (y0 + thick + run, BACK_H),
        (y0 + run, BACK_H)]
panel = (cq.Workplane("YZ")
         .polyline(prof).close().extrude(W)
         .translate((-W / 2, 0, 0)))

# ---- two 20 mm thumb tabs on the front edge ----
def thumb_tab(cx):
    t = (cq.Workplane("XY")
         .box(TAB_W, WALL, TAB_H, centered=(True, False, False))
         .translate((cx, 0.0, BASE_T)))
    t = t.faces(">Z").edges().fillet(2.0)
    return t

result = base.union(panel).union(thumb_tab(-TAB_CX)).union(thumb_tab(TAB_CX))
# soften the top edge of the back panel so it cannot dig into a book
result = result.faces(">Z").edges().fillet(1.5)