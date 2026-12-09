import cadquery as cq

# ---------------- parameters (mm) ----------------
FLANGE_R = 15.0          # 30 mm dia flanges
FLANGE_T = 2.0           # 2 mm walls
CORE_R   = 10.0          # 20 mm core
GAP      = 8.0           # flange spacing
TOTAL_H  = 2 * FLANGE_T + GAP          # 12 mm overall

SLOT_W   = 6.0           # entry slot width
SLOT_X0  = 3.0           # how far inboard the slot reaches (past the core wall)

TAB_PROJ = 12.0          # thumb tab radial projection
TAB_W    = 12.0          # thumb tab width
TAB_T    = 3.0           # thumb tab thickness (flush with bottom face)

# ---------------- spool body ----------------
bottom = cq.Workplane("XY").circle(FLANGE_R).extrude(FLANGE_T)
core   = cq.Workplane("XY").workplane(offset=FLANGE_T).circle(CORE_R).extrude(GAP)
top    = (cq.Workplane("XY").workplane(offset=FLANGE_T + GAP)
          .circle(FLANGE_R).extrude(FLANGE_T))
spool  = bottom.union(core).union(top)

# ---------------- thumb tab (opposite the slot, sits on the bed) ------------
tab_x_out = -(FLANGE_R + TAB_PROJ)     # -27
tab_x_in  = -(FLANGE_R - 3.0)          # -12 (3 mm overlap into the flange)
tab_len   = tab_x_in - tab_x_out
tab_cx    = 0.5 * (tab_x_out + tab_x_in)
tab_body = (cq.Workplane("XY")
            .moveTo(tab_cx, 0)
            .rect(tab_len, TAB_W)
            .extrude(TAB_T))
tab_tip = (cq.Workplane("XY")
           .center(tab_x_out + TAB_W / 2.0, 0)
           .circle(TAB_W / 2.0)
           .extrude(TAB_T))
tab = tab_body.union(tab_tip)

# ---------------- 6 mm entry slot at one end ----------------
slot = (cq.Workplane("XY")
        .workplane(offset=FLANGE_T)                 # start on the bottom flange face
        .moveTo(0.5 * (SLOT_X0 + 20.0), 0)
        .rect(20.0 - SLOT_X0, SLOT_W)               # 6 mm wide, opens past the rim
        .extrude(TOTAL_H))                          # through top flange + core groove

result = spool.union(tab).cut(slot).clean()