"""Leak Detector Rev 1 board in the 58 x 52 x 24/6 (inner) IP65 box: LibreCAD layout DXF, v4 2026-12-22 (v3 same day, v2 2026-12-21).

Run by make.py: build_leak.py sil.json dump.json probe_dump.json OUT.dxf
Adapted from Garage-Door-Controller's build_gdo.py v10. New drawing, mm ($INSUNITS 4).
Board: leak_detector.kicad_pcb 2026-12-22 15:59 save (sha256 e5ee42a4..., repo commit 849bf16). Board views come
from sil.json (sil_leak.py, KiCad GLB per part). The probe board (E1-E4, R5) is a PCB of its own:
v4 adds it, assembled on its M8 bolts, in a strip under the box views (probe_dump.json, 3rd argument).
v3 changes the board only (outline, H1, J1, LED1, plug model); every box parameter is as in v2.
Box frame: X along the cavity length (0 = USB-end inner wall face), Y across (0 = near long-wall inner face),
Z up (0 = inner floor). Every box figure is a parameter with its provenance; replace with the measured box and re-run.
Dimension text is explicit (LibreCAD dxf2pdf mis-formats measured labels).
"""
import json, sys
from decimal import Decimal, ROUND_HALF_UP
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

SIL, DUMP, PDUMP, OUT = sys.argv[1:5]
S = json.load(open(SIL)); D = json.load(open(DUMP))

# ------------------------------------------------------------------ box (listing image "Inner Size"; NOT measured)
L_IN = 58.0        # [S listing image "2.3in/58mm", +/-2]
W_IN = 52.0        # [S listing image "2.0in/52mm", +/-2]
D_BASE = 24.0      # [S listing image "0.9in/24mm", +/-2] inner floor to base rim
D_LID = 6.0        # [S listing image "0.2in/6mm", +/-2] lid inner depth
CLR_X = CLR_Y = 36.0   # [S listing image "1.4in/36mm" x2] clear span between the corner bosses
NOTCH_X = (L_IN - CLR_X) / 2    # [D] 11.0: corner boss intrusion along the length
NOTCH_Y = (W_IN - CLR_Y) / 2    # [D] 8.0: across
OUT_S = (63.0, 58.0, 35.0)   # [S listing image "Outer Size" 2.5in/63, 2.3in/58, 1.4in/35], Bill 12-21
T_WALL = 3.0       # [Bill 12-21 "box is typically 3mm wall thickness"]; listing outer - inner gives 2.5 along, 3.0 across [D]
T_FLOOR = 2.5      # [D] 35 outer - 24 - 6 = 5 for floor + lid; the equal split is [I]
T_LID = 2.5        # [D/I] as above
INSERT = (4.5, 4.0, 4.8)        # [I photo] brass insert centre (in from the end wall, in from the long wall), OD
FB = [(7.0, W_IN / 2), (51.0, W_IN / 2)]   # [I photo, +/-3: the photo is oblique] cross-shaped floor bosses
FB_ARM, FB_RIB, FB_OD, FB_H = 9.0, 1.6, 4.5, 4.0   # [I photo]; HEIGHT NOT KNOWN, drawn 4 as a placeholder
FMARK = [(10.0, 15.0), (45.5, 37.0)]       # [I photo] round floor marks, dia ~5, purpose unknown
L_OUT, W_OUT = L_IN + 2 * T_WALL, W_IN + 2 * T_WALL

# ------------------------------------------------------------------ board + parts
SO = 3.0           # standoff [I]: the GDO's 3 mm nylon practice [Bill 2026-12-18 for the GDO]; NOT confirmed for this
                   # board, whose hole carries a 10 mm hex-spacer model (10 puts the USB hole across the rim [D])
SO_OD = 5.5        # [I] M3 hex standoff across flats, drawn round
E = D['edges'][0]; KX0, KY0 = E['start']; KX1, KY1 = E['end']    # Edge.Cuts rect [M dump]
BW, BL = KX1 - KX0, KY1 - KY0                                     # 17.97 x 22.36 (v2: 18.02 x 23.27)
HOLE = [f for f in D['fps'] if f['ref'] == 'H1'][0]['holes'][0]['pos']   # [M] the one M3 hole, 89.015, 88.22 = board centre
USB_FACE_KY, USB_CX = 73.815, (84.569 + 93.509) / 2      # [M meas.py] XIAO C3 mouth face y; x centre 89.039
USB_CZ = (13.595 + 16.805) / 2                            # [M] mouth face z 13.595..16.805 -> 15.20 above board bottom
XIAO_TOP = 16.805                                         # [M] XIAO C3 top above the board bottom
LED_TOP = 15.395                                          # [M LED1.glb] socketed LED top
LED_KY = 99.985                                           # [M] LED1 y max, 0.585 past the board edge
PLUG_W, PLUG_T = 10.65, 5.70                              # [M cable STEP on Bill's board, same model as the GDO] overmold
PLUG_BACK_KY = 52.040                                     # [M plugend2.py] strain-relief back (cable starts)
SR_OD, CABLE_OD = 4.4, 3.3                                # [M GDO model]: NOT the cable in hand
PLUG_L = USB_FACE_KY - PLUG_BACK_KY                       # [D] 21.775, receptacle mouth to strain-relief back
J1_PINS_KX = (90.61, 93.15)                               # [M pcbnew] J1 pads 1, 2
J1_PAD_KY = 95.94                                         # [M pcbnew]
J1_CKX = sum(J1_PINS_KX) / 2
J1_FACE_KY = 99.19                                        # [M J1.glb, GCT TBC05 model] wire-entry face
J1_ENTRY_Z = (3.20 + 4.52) / 2                            # [M GCT model, j1.py view] wire hole above the board bottom, centre 3.86
J1_PIN_BOT = 1.905                                        # [M GCT model] pins end this far below the board bottom
SOCK_PIN_BOT = 1.505                                      # [M U1.glb node 3] socket pins below the board bottom
GW = dict(pn='GRO025121A', hole=6.4, gw=3.0, id=4.0, od=9.5, thk=8.0, r=2.0)   # [S Essentra cat. p.410; Bill 12-21
                                                          # "4mm ID", "drill hole 6.4"]; r [I, sketch]
GL_Z = 7.0                                                # probe-cable hole centre above the floor: J1 entry SO + 3.86,
                                                          # raised so the flange clears the floor fillet [D]
IN_U = GW['thk'] / 2 - T_WALL / 2                         # [D] 2.5: grommet stands this far inside the wall
# v1 (12-21, superseded): a USB grommet too, GX 29.5, J1 2.84 from the probe grommet - no room for a tie.
# v2: no USB grommet [Bill 12-21 "cut the usb-c side to fit the body thru, so no grommet there"]; the plug overmold
# straddles the USB-end wall in a rectangular cutout [Bill: "the usb-c straddling the box wall"].
OVM = (0.425, 15.325)      # [M plugend2.py, cable STEP on Bill's board] overmold 10.65 x 5.70 runs this far from the XIAO mouth; strain relief to 21.775
CUT_CLR = 0.25             # [I] cutout clearance per side over the overmold: fit to the cable in hand
CUT_W, CUT_H = PLUG_W + 2 * CUT_CLR, PLUG_T + 2 * CUT_CLR    # [D] 11.15 x 6.20
G_MOUTH = 6.5              # XIAO mouth -> USB-end wall inner face [D]: near mid-window, overmold 6.08 inside / 5.82 outside
G_WIN = (OVM[0], OVM[1] - T_WALL)                         # [D] 0.43 .. 12.33: the wall stays on the overmold
GX = G_MOUTH + (KY0 - USB_FACE_KY)                         # [D] 9.725: USB-end inner wall -> board USB edge
TIE_W, TIE_HEAD = 2.5, (4.5, 3.0)                         # [I] small cable tie: band width; head length, stand-off past the band
GY = (W_IN - BW) / 2   # board centred across the cavity [D] 17.015

def bx(ky): return ky - KY0 + GX          # KiCad y -> box X
def by(kx): return kx - KX0 + GY          # KiCad x -> box Y

# ------------------------------------------------------------------ sheet placement
FY = -80.0           # elevations: inner floor (Z 0) line on the sheet
SBX = 112.0          # section B-B: Y 0 at this sheet x
NX, NY = 104.0, 66.0  # notes block top-left

doc = ezdxf.new('R2007', setup=True)
doc.header['$INSUNITS'] = 4; doc.header['$MEASUREMENT'] = 1; doc.header['$LTSCALE'] = 1.0
if 'DASHEDTINY' not in doc.linetypes:
    doc.linetypes.add('DASHEDTINY', pattern=[1.5, 1.0, -0.5], description='Dashed tiny __ __ __')
LAYERS = [('BOX', 7, 'CONTINUOUS', 35), ('BOX_LID', 8, 'DASHED', 18), ('BOX_ASSUMED', 30, 'DASHEDTINY', 18),
          ('PCB', 94, 'CONTINUOUS', 25), ('PCB_MODULES', 5, 'CONTINUOUS', 25), ('PCB_PARTS', 8, 'CONTINUOUS', 18),
          ('PCB_HIDDEN', 8, 'DASHEDTINY', 13), ('STANDOFF', 4, 'CONTINUOUS', 25), ('ENVELOPE', 6, 'DASHED', 18),
          ('CUTOUT', 1, 'CONTINUOUS', 35), ('GROMMET', 200, 'CONTINUOUS', 30), ('USB_CABLE', 6, 'CONTINUOUS', 25),
          ('CONFLICT', 1, 'DASHED', 25), ('CENTER', 2, 'CENTER', 13), ('DIMENSIONS', 3, 'CONTINUOUS', 13),
          ('TEXT', 7, 'CONTINUOUS', 18), ('NOTES', 7, 'CONTINUOUS', 18), ('BORDER', 8, 'CONTINUOUS', 13), ('HARDWARE', 7, 'CONTINUOUS', 25)]
for n, c, lt, lw in LAYERS:
    doc.layers.add(n, color=c, linetype=lt, lineweight=lw)
DT, DA = 1.5, 1.0
ds = doc.dimstyles.get('Standard')
for k, v in dict(dimtxt=DT, dimasz=DA, dimexo=0.6, dimexe=0.8, dimgap=0.5, dimtad=1, dimdec=2,
                 dimclrd=3, dimclre=3, dimclrt=3, dimtxsty='Standard').items():
    ds.dxf.set(k, v)
for k, v in {'$DIMSTYLE': 'Standard', '$DIMTXSTY': 'Standard', '$DIMTXT': DT, '$DIMASZ': DA, '$DIMEXO': 0.6,
             '$DIMEXE': 0.8, '$DIMGAP': 0.5, '$DIMTAD': 1, '$DIMDEC': 2, '$DIMLFAC': 1.0, '$DIMTSZ': 0.0,
             '$DIMCLRD': 3, '$DIMCLRE': 3, '$DIMCLRT': 3, '$DIMSCALE': 1.0}.items():
    doc.header[k] = v              # LibreCAD sizes dims from the header vars, not the dimstyle table
msp = doc.modelspace()

def A(lay, **kw): return dict(layer=lay, **kw)
def poly(m, pts, lay, close=False, **kw): m.add_lwpolyline(pts, close=close, dxfattribs=A(lay, **kw))
def rect(m, x0, y0, x1, y1, lay, **kw): poly(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], lay, close=True, **kw)
def line(m, a, b, lay, **kw): m.add_line(a, b, dxfattribs=A(lay, **kw))
def circ(m, c, r, lay, **kw): m.add_circle(c, r, dxfattribs=A(lay, **kw))
def T(s, p, h=1.6, lay='TEXT', al=None, rot=0):
    t = msp.add_text(s, height=h, rotation=rot, dxfattribs=A(lay))
    t.set_placement(p, align=al) if al else setattr(t.dxf, 'insert', p)
def lead(a, b): line(msp, a, b, 'TEXT')
def f(v, n=2):                                           # half-up, as LibreCAD rounds its own labels (v3: 23.625 read 23.62 and 23.63)
    s = str(Decimal(str(round(v, 6))).quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP))
    return s.rstrip('0').rstrip('.') if '.' in s else s
def hdim(a, b, y, s):
    msp.add_linear_dim(base=(a[0], y), p1=a, p2=b, angle=0, text=s, dimstyle='Standard', dxfattribs=A('DIMENSIONS')).render()
def vdim(a, b, x, s):
    msp.add_linear_dim(base=(x, a[1]), p1=a, p2=b, angle=90, text=s, dimstyle='Standard', dxfattribs=A('DIMENSIONS')).render()

# ------------------------------------------------------------------ board blocks (local: board USB/near corner = 0,0)
LAY = {'BOARD': 'PCB', 'MODULES': 'PCB_MODULES', 'PARTS': 'PCB_PARTS', 'PLUG': 'USB_CABLE'}
XF = {'plan':  lambda u, v: (-v - KY0, u - KX0),     # (x,-y) -> (X, Y): a 90 deg rotation of the KiCad top view
      'front': lambda u, v: (u - KY0, v),            # (y, z) -> (X, Z above board bottom)
      'sec_b': lambda u, v: (u - KX0, v)}            # (x, z) -> (Y, Z above board bottom)
BLK = {'plan': 'LEAK_PLAN', 'front': 'LEAK_FRONT', 'sec_b': 'LEAK_SECB'}
for v, bname in BLK.items():
    blk = doc.blocks.new(bname)
    for g in S[v]['groups']:
        for r in g['runs']:
            lay = LAY[g['cat']] if r['vis'] else 'PCB_HIDDEN'
            poly(blk, [XF[v](*p) for p in r['pts']], lay)
pl, fr, sb = (doc.blocks.get(BLK[k]) for k in ('plan', 'front', 'sec_b'))
hx, hy = HOLE
c = (hy - KY0, hx - KX0)                                 # standoff + mounting hole
circ(pl, c, 1.6, 'STANDOFF'); circ(pl, c, SO_OD / 2, 'STANDOFF', linetype='DASHEDTINY')
line(pl, (c[0] - 4, c[1]), (c[0] + 4, c[1]), 'CENTER'); line(pl, (c[0], c[1] - 4), (c[0], c[1] + 4), 'CENTER')
rect(fr, c[0] - SO_OD / 2, -SO, c[0] + SO_OD / 2, 0, 'STANDOFF', linetype='DASHEDTINY')
rect(sb, c[1] - SO_OD / 2, -SO, c[1] + SO_OD / 2, 0, 'STANDOFF')

# grommet blocks: SIDE origin = axis at mid-groove, axis along x; FRONT origin = centre
def grommet(g):
    b = doc.blocks.new(g['pn'] + '_SIDE')
    t, w, ro, r = g['thk'] / 2, g['gw'] / 2, g['od'] / 2, g['r']
    for s_ in (-1, 1):
        k = s_ * 0.41421356 if r else 0
        pts = [(s_ * w, -ro, 0), (s_ * (t - r), -ro, k), (s_ * t, -ro + r, 0), (s_ * t, ro - r, k), (s_ * (t - r), ro, 0), (s_ * w, ro, 0)]
        b.add_lwpolyline(pts, format='xyb', close=True, dxfattribs=A('GROMMET'))
        line(b, (-w, s_ * g['hole'] / 2), (w, s_ * g['hole'] / 2), 'GROMMET', linetype='DASHEDTINY')
        line(b, (-t, s_ * g['id'] / 2), (t, s_ * g['id'] / 2), 'GROMMET', linetype='DASHEDTINY')
    c_ = doc.blocks.new(g['pn'] + '_FRONT')
    circ(c_, (0, 0), ro, 'GROMMET'); circ(c_, (0, 0), g['id'] / 2, 'GROMMET')
grommet(GW)
def put(name, p): msp.add_blockref(name, p, dxfattribs=A('GROMMET'))
pe = bx(USB_FACE_KY)                                     # plug mouth X
def cable(cy):                                           # side view of the USB cable leaving the strain relief, outside the box
    x0 = pe - PLUG_L
    for s_ in (-1, 1):
        y_ = cy + s_ * CABLE_OD / 2
        line(msp, (x0 - 4, y_), (x0, y_), 'USB_CABLE')
def tie(xf, cy, hd, lay='ENVELOPE'):                     # cable tie on the probe cable: band at xf (inner face), head on side hd
    h = CABLE_OD / 2 + 0.6
    rect(msp, xf - TIE_W, cy - h, xf, cy + h, lay)
    rect(msp, xf - TIE_HEAD[0], cy + hd * h, xf, cy + hd * (h + TIE_HEAD[1]), lay)

msp.add_blockref('LEAK_PLAN', (GX, GY), dxfattribs=A('PCB'))
msp.add_blockref('LEAK_FRONT', (GX, FY + SO), dxfattribs=A('PCB'))
msp.add_blockref('LEAK_SECB', (SBX + GY, FY + SO), dxfattribs=A('PCB'))

# ------------------------------------------------------------------ PLAN (lid off)
rect(msp, -T_WALL, -T_WALL, L_IN + T_WALL, W_IN + T_WALL, 'BOX_ASSUMED')           # outer: wall thickness [I]
nx, ny = NOTCH_X, NOTCH_Y                                                        # cavity with corner bosses [D]
poly(msp, [(0, ny), (0, W_IN - ny), (nx, W_IN - ny), (nx, W_IN), (L_IN - nx, W_IN), (L_IN - nx, W_IN - ny),
           (L_IN, W_IN - ny), (L_IN, ny), (L_IN - nx, ny), (L_IN - nx, 0), (nx, 0), (nx, ny)], 'BOX', close=True)
for cx in (INSERT[0], L_IN - INSERT[0]):
    for cy in (INSERT[1], W_IN - INSERT[1]):
        circ(msp, (cx, cy), INSERT[2] / 2, 'BOX_ASSUMED')
def fboss_plan(x, y):
    a, r = FB_ARM / 2, FB_RIB / 2
    rect(msp, x - a, y - r, x + a, y + r, 'BOX_ASSUMED'); rect(msp, x - r, y - a, x + r, y + a, 'BOX_ASSUMED')
    circ(msp, (x, y), FB_OD / 2, 'BOX_ASSUMED'); circ(msp, (x, y), 1.0, 'BOX_ASSUMED')
for x, y in FB: fboss_plan(x, y)
for x, y in FMARK: circ(msp, (x, y), 2.5, 'BOX_ASSUMED')
line(msp, (-17, W_IN / 2), (L_IN + T_WALL + 4, W_IN / 2), 'CENTER')
T('CL', (-20.5, W_IN / 2 - 0.6), 1.2)
yc = by(USB_CX)                                       # USB cutout in the USB-end wall: the overmold straddles it
rect(msp, -T_WALL, yc - CUT_W / 2, 0, yc + CUT_W / 2, 'CUTOUT')
cable(yc)
gy = by(J1_CKX)                                       # probe-cable grommet in the far end wall
rect(msp, L_IN, gy - GW['hole'] / 2, L_IN + T_WALL, gy + GW['hole'] / 2, 'CUTOUT')
put(GW['pn'] + '_SIDE', (L_IN + T_WALL / 2, gy))
j1face = bx(J1_FACE_KY)
for kx in J1_PINS_KX:
    yy = gy + (by(kx) - gy) * 0.3
    poly(msp, [(j1face, by(kx)), (j1face + 1.0, by(kx)), (L_IN - IN_U, yy), (L_IN + T_WALL + 9, yy)], 'ENVELOPE')
TIE_X = L_IN - IN_U - 0.5                             # tie band's outer face, 0.5 off the grommet's inner flange
tie(TIE_X, gy, +1)
T('cable tie [I]', (TIE_X - 4, gy + 9.0), 1.2)
lead((TIE_X - 2, gy + CABLE_OD / 2 + 0.6 + TIE_HEAD[1]), (TIE_X - 1, gy + 8.6))
# the left floor boss reaches under the board's USB edge: height unknown, box not in hand [Bill 12-21]
x_, y_ = FB[0]
circ(msp, (x_, y_), FB_ARM / 2 + 1.0, 'CONFLICT')
T('floor boss under board edge: see note 6', (x_ - 4, -T_WALL - 23), 1.2)
lead((x_ + 1.5, y_ - FB_ARM / 2 - 1.0), (x_ + 3, -T_WALL - 21.5))

top = W_IN + T_WALL
hdim((0, W_IN - ny), (L_IN, W_IN - ny), top + 9, f'{f(L_IN, 1)} cavity [S listing +/-2]')
hdim((nx, W_IN), (L_IN - nx, W_IN), top + 3.5, f'{f(CLR_X, 0)} [S]')
hdim((-T_WALL, W_IN + T_WALL), (L_IN + T_WALL, W_IN + T_WALL), top + 15, f'{f(L_OUT, 1)} outer [wall {f(T_WALL)}; listing {f(OUT_S[0], 0)}]')
hdim((0, GY), (GX, GY), -T_WALL - 6, f'{f(GX, 1)}')
hdim((GX, GY), (GX + BL, GY), -T_WALL - 6, f'{f(BL)} board')
hdim((GX + BL, GY), (L_IN, GY), -T_WALL - 6, f'{f(L_IN - GX - BL)}')
hdim((0, ny), (bx(hy), by(hx)), -T_WALL - 12, f'M3 hole {f(bx(hy))}')
hdim((L_IN - IN_U - 0.0, gy), (j1face, gy), -T_WALL - 17, f(L_IN - IN_U - j1face))
T(f'J1 face to grommet {f(L_IN - IN_U - j1face)}', (j1face - 21.5, -T_WALL - 18.6), 1.2)
vdim((L_IN - nx, 0), (L_IN - nx, W_IN), L_IN + T_WALL + 22, f'{f(W_IN, 1)} cavity [S +/-2]')
vdim((L_IN, ny), (L_IN, W_IN - ny), L_IN + T_WALL + 15, f'{f(CLR_Y, 0)} [S]')
vdim((L_IN + T_WALL, -T_WALL), (L_IN + T_WALL, W_IN + T_WALL), L_IN + T_WALL + 29, f'{f(W_OUT, 1)} outer [S]')
hdim((pe - PLUG_L, yc - SR_OD / 2), (pe, yc - PLUG_W / 2), yc - PLUG_W / 2 - 4, f'plug {f(PLUG_L)}')
hdim((0, yc + CUT_W / 2), (pe, yc + PLUG_W / 2), yc + CUT_W / 2 + 3, f'{f(G_MOUTH, 1)}')
T('PLAN  (lid off)  model 1:1 mm', (-T_WALL, top + 21), 2.2)
T("USB-C cable, no grommet", (-T_WALL - 1, yc + CUT_W / 2 + 8.5), 1.2, al=TA.BOTTOM_RIGHT)
T(f"cutout {f(CUT_W)} x {f(CUT_H)}", (-T_WALL - 1, yc + CUT_W / 2 + 6.5), 1.2, al=TA.BOTTOM_RIGHT)
T(GW['pn'], (L_IN + T_WALL + 1.5, gy + GW['od'] / 2 + 1.2), 1.2)
T('to probe', (L_IN + T_WALL + 4, gy - GW['od'] / 2 - 2.6), 1.2)
T(f'M3  CL {by(hx) - W_IN / 2:+.2f}', (bx(hy) - 9.0, GY - 2.6), 1.2)
lead((bx(hy) - 1.0, by(hx) - 1.4), (bx(hy) - 3.0, GY - 1.0))
T('XIAO', (GX + 2.0, GY + BW + 1.2), 1.2)
T('J1', (j1face - 2.2, by(J1_CKX) + 3.6), 1.2)
T('LED1', (bx(LED_KY) - 6.5, by(83.4) - 4.8), 1.2)
T('dashed orange = wall, corner inserts, floor bosses and marks read off the listing photo [I]', (0, -T_WALL - 27), 1.2)

# ------------------------------------------------------------------ ELEVATION A-A (near long wall removed)
z0 = FY
H_TOP = D_BASE + D_LID
rect(msp, -T_WALL, z0 - T_FLOOR, L_IN + T_WALL, z0, 'BOX_ASSUMED')                                  # floor [I]
rect(msp, -T_WALL, z0, 0, z0 + D_BASE, 'BOX_ASSUMED'); rect(msp, L_IN, z0, L_IN + T_WALL, z0 + D_BASE, 'BOX_ASSUMED')
line(msp, (0, z0), (L_IN, z0), 'BOX'); line(msp, (0, z0), (0, z0 + D_BASE), 'BOX'); line(msp, (L_IN, z0), (L_IN, z0 + D_BASE), 'BOX')
line(msp, (-T_WALL, z0 + D_BASE), (L_IN + T_WALL, z0 + D_BASE), 'BOX_LID')                          # rim line (seam)
rect(msp, -T_WALL, z0 + D_BASE, L_IN + T_WALL, z0 + H_TOP + T_LID, 'BOX_LID')                        # lid (closed)
line(msp, (0, z0 + H_TOP), (L_IN, z0 + H_TOP), 'BOX_LID')                                           # lid inner ceiling
for xx in (NOTCH_X, L_IN - NOTCH_X):
    line(msp, (xx, z0), (xx, z0 + D_BASE), 'BOX_ASSUMED')                                          # far corner bosses
for x, y in FB:
    rect(msp, x - FB_ARM / 2, z0, x + FB_ARM / 2, z0 + FB_H, 'BOX_ASSUMED')
    rect(msp, x - FB_OD / 2, z0, x + FB_OD / 2, z0 + FB_H, 'BOX_ASSUMED')
T(f'floor bosses: height unknown, {f(FB_H, 0)} drawn', (FB[0][0] - 4.5, z0 - T_FLOOR - 3.0), 1.2)
lead((FB[0][0], z0 + 0.5), (FB[0][0] - 1, z0 - T_FLOOR - 1.6))
zc = z0 + SO + USB_CZ
nb = SO + USB_CZ - CUT_H / 2
nt = SO + USB_CZ + CUT_H / 2
rect(msp, -T_WALL, z0 + nb, 0, z0 + nt, 'CUTOUT')
cable(zc)
rect(msp, L_IN, z0 + GL_Z - GW['hole'] / 2, L_IN + T_WALL, z0 + GL_Z + GW['hole'] / 2, 'CUTOUT')
put(GW['pn'] + '_SIDE', (L_IN + T_WALL / 2, z0 + GL_Z))
jz = z0 + SO + J1_ENTRY_Z
for dz in (-0.6, 0.6):
    poly(msp, [(j1face, jz + dz), (j1face + 1.0, jz + dz), (L_IN - IN_U, z0 + GL_Z + dz), (L_IN + T_WALL + 9, z0 + GL_Z + dz)], 'ENVELOPE')
tie(TIE_X, z0 + GL_Z, +1)                                 # head up: the boss below is of unknown height
vdim((L_IN + T_WALL, z0), (L_IN + T_WALL, z0 + GL_Z), L_IN + T_WALL + 13, f'{f(GL_Z, 0)} probe hole')
T(GW['pn'], (L_IN + T_WALL + 0.6, z0 + GL_Z + GW['od'] / 2 + 2.8), 1.2)
T(f"hole {f(GW['hole'])}", (L_IN + T_WALL + 0.6, z0 + GL_Z + GW['od'] / 2 + 1.0), 1.2)
xL = -T_WALL
vdim((xL, z0), (xL, z0 + SO), xL - 4, f'{f(SO, 1)} standoff [I]')
vdim((xL, z0), (xL, zc), xL - 19, f'{f(SO + USB_CZ)} USB centre')
vdim((xL, z0), (xL, z0 + D_BASE), xL - 27, f'{f(D_BASE, 0)} base [S +/-2]')
vdim((xL, z0), (xL, z0 + H_TOP), xL - 35, f'{f(H_TOP, 0)} to lid [S +/-2 each]')
xr = L_IN + T_WALL + 22
xm = bx(85.0)
vdim((xm, z0 + SO + XIAO_TOP), (xm, z0 + H_TOP), xr, f'{f(H_TOP - SO - XIAO_TOP, 1)}')
T('XIAO top to lid ceiling', (xr + 1.8, z0 + H_TOP - 2.6), 1.2)
vdim((xm, z0), (xm, z0 + SO + XIAO_TOP), xr + 7, f'{f(SO + XIAO_TOP)} XIAO top')
T(f"USB cutout: all in the base, top {f(D_BASE - nt)} below the rim; plug overmold straddles the wall",
  (0.5, z0 + H_TOP + T_LID + 1.5), 1.2)
T(f'J1 pins end {f(SO - J1_PIN_BOT)} above floor [model]', (j1face - 26, z0 - T_FLOOR - 6.0), 1.2)
lead((bx(J1_PAD_KY), z0 + SO - J1_PIN_BOT), (j1face - 6, z0 - T_FLOOR - 4.6))
T('ELEVATION A-A  (near long wall removed; lid shown closed, dashed)  model 1:1 mm', (-T_WALL - 38, z0 + H_TOP + T_LID + 6), 2.2)

# ------------------------------------------------------------------ SECTION B-B (looking at the USB-end wall from inside)
sx = SBX
rect(msp, sx - T_WALL, z0 - T_FLOOR, sx + W_IN + T_WALL, z0, 'BOX_ASSUMED')
rect(msp, sx - T_WALL, z0, sx, z0 + D_BASE, 'BOX_ASSUMED'); rect(msp, sx + W_IN, z0, sx + W_IN + T_WALL, z0 + D_BASE, 'BOX_ASSUMED')
rect(msp, sx - T_WALL, z0 + D_BASE, sx + W_IN + T_WALL, z0 + H_TOP + T_LID, 'BOX_LID')
line(msp, (sx, z0 + H_TOP), (sx + W_IN, z0 + H_TOP), 'BOX_LID')
poly(msp, [(sx, z0 + D_BASE), (sx, z0), (sx + W_IN, z0), (sx + W_IN, z0 + D_BASE)], 'BOX')
line(msp, (sx, z0 + D_BASE), (sx + W_IN, z0 + D_BASE), 'BOX')                              # end-wall rim edge
for yy in (NOTCH_Y, W_IN - NOTCH_Y):
    line(msp, (sx + yy, z0), (sx + yy, z0 + D_BASE), 'BOX_ASSUMED')
x, y = FB[0]                                                                                # boss under the board's USB edge
rect(msp, sx + y - FB_ARM / 2, z0, sx + y + FB_ARM / 2, z0 + FB_H, 'BOX_ASSUMED')
yC = sx + yc
hw, hh = CUT_W / 2, CUT_H / 2
rect(msp, yC - hw, zc - hh, yC + hw, zc + hh, 'CUTOUT')
hdim((yC - hw, zc + hh), (yC + hw, zc + hh), z0 + H_TOP + T_LID + 5, f"{f(CUT_W)} cutout")
vdim((yC + hw, zc - hh), (yC + hw, zc + hh), sx + W_IN + T_WALL + 19, f'{f(CUT_H)}')
vdim((yC, z0 + nt), (yC, z0 + D_BASE), sx + W_IN + T_WALL + 5, f'{f(D_BASE - nt)} to rim')
vdim((sx + W_IN, z0), (yC, zc), sx + W_IN + T_WALL + 12, f'{f(SO + USB_CZ)} centre')
hdim((sx, z0 - T_FLOOR), (yC, z0 - T_FLOOR), z0 - T_FLOOR - 5, f'{f(yc)}  (CL {yc - W_IN / 2:+.2f})')
T(f'magenta = USB-C plug {f(PLUG_W)} x {f(PLUG_T, 1)} [model]', (sx - T_WALL, z0 + H_TOP + T_LID + 1.5), 1.2)
T('SECTION B-B  (looking at the USB-end wall from inside)', (sx - T_WALL, z0 + H_TOP + T_LID + 11), 2.2)

# ------------------------------------------------------------------ DETAIL C: the grommet, 1:1
DX, DY = 196.0, -96.0
T('DETAIL C  grommet (1 off, probe cable)', (DX - 6, DY + 9), 2.2)
c_ = (DX + 1, DY)
circ(msp, c_, GW['hole'] / 2, 'CUTOUT', linetype='DASHEDTINY'); put(GW['pn'] + '_FRONT', c_)
e_ = (DX + 17, c_[1])
for a_, b_ in (((c_[0] - 8, c_[1]), (c_[0] + 8, c_[1])), ((c_[0], c_[1] - 7), (c_[0], c_[1] + 7)), ((e_[0] - 6, e_[1]), (e_[0] + 6, e_[1]))):
    line(msp, a_, b_, 'CENTER')
put(GW['pn'] + '_SIDE', e_)
T(f"{GW['pn']}  probe cable  [S p.410]", (DX - 6, c_[1] - 9.5), 1.4)
T(f"hole {f(GW['hole'])}  groove {f(GW['gw'])}  ID {f(GW['id'])}", (DX - 6, c_[1] - 12), 1.2)
T(f"OD {f(GW['od'])}  overall {f(GW['thk'])}", (DX - 6, c_[1] - 14.2), 1.2)

# ------------------------------------------------------------------ title, notes, border
GAP_J = L_IN - IN_U - j1face                              # [D] J1 entry face to the probe grommet's inner flange
T('LEAK DETECTOR REV 1  in  IP65 BOX, 63 x 58 x 35 OUTER, 58 x 52 x 24 + 6 INNER (listing)  -  LAYOUT v4  2026-12-22  -  mm',
  (-T_WALL - 32, top + 30), 3.0)
NOTES = [
    'NOTES  (provenance: [M] measured  [S] spec / listing  [D] derived  [I] inferred, not tested)',
    f'1. Board: leak_detector.kicad_pcb 12-22 15:59 save (sha256 e5ee42a4...), {f(BW)} x {f(BL)} x 1.6 [M]. Outlines are',
    f'   the KiCad 3D models [M model]: XIAO ESP32-C3 top {f(XIAO_TOP)} above the board bottom, USB-C mouth centre {f(USB_CZ)};',
    f'   LED1 top {f(LED_TOP)} (socketed), {f(LED_KY - KY1, 1)} past the board edge. J1 is the GCT TBC05 model.',
    '   The probe board (E1-E4, R5) is a separate PCB: see PROBE ASSEMBLY below.',
    f'2. Box: listing images only, not a box in hand (box not bought). Inner 58 x 52 x 24 + 6 lid, +/-2 [S]; outer',
    f'   {f(OUT_S[0], 0)} x {f(OUT_S[1], 0)} x {f(OUT_S[2], 0)} [S]. Wall {f(T_WALL)} [Bill, "typically"]; floor, lid {f(T_FLOOR)} [D/I]. Inserts, floor bosses',
    '   and marks are read off the photo [I]; boss height unknown.',
    f'3. Standoff {f(SO, 0)} mm drawn [I]: NOT settled - set it with the box in hand. Window [D]: at least the J1 pins',
    f'   ({f(J1_PIN_BOT)} below the board) plus any boss under them; at most {f(D_BASE - 1.5 - USB_CZ - CUT_H / 2)} to keep 1.5 of wall above the',
    f'   cutout [I web]. On {f(SO, 0)}: XIAO top {f(SO + XIAO_TOP)}, {f(H_TOP - SO - XIAO_TOP, 1)} under the lid [D]. One M3 hole: the board can turn on it.',
    f"4. USB: no grommet [Bill]. Cutout {f(CUT_W)} x {f(CUT_H)} in the USB-end wall, centre Z {f(SO + USB_CZ)}, CL {yc - W_IN / 2:+.2f}, top",
    f"   {f(D_BASE - nt)} below the rim [D]. The overmold ({f(PLUG_W)} x {f(PLUG_T, 1)}, {f(OVM[0])}..{f(OVM[1])} from the XIAO mouth [M model,",
    f"   not the cable in hand]) straddles the wall: mouth {f(G_MOUTH, 1)} inside it, {f(G_MOUTH - OVM[0])} of overmold inside, {f(OVM[1] - G_MOUTH - T_WALL)} outside.",
    f"   Any mouth-to-wall from {f(G_WIN[0])} to {f(G_WIN[1])} keeps the wall on the overmold [D]. Fit the cutout to the cable",
    f"   ({f(CUT_CLR)} a side [I]); plug in from outside after the board is screwed down. Seal round the overmold for IP65.",
    f"5. Probe cable: {GW['pn']} [S p.410], hole {f(GW['hole'])} (1/4 in drill) at Z {f(GL_Z, 0)}, CL +{f(gy - W_IN / 2)}, in line with J1.",
    f"   Groove {f(GW['gw'])} = the {f(T_WALL)} wall: a thicker wall will not seat it. J1 face to grommet {f(GAP_J)} [D]. Cable tie",
    f"   cinched on the cable against the grommet's inner flange as a pull-out stop [I], head up.",
    f'6. CHECK with the box: the floor boss at X ~{f(FB[0][0], 0)} [I photo, +/-3] reaches ~{f(FB[0][0] + FB_ARM / 2 - GX, 1)} under the board\'s USB edge;',
    f'   U1 socket pins end {f(SO - SOCK_PIN_BOT)} above the floor [D]. If it is taller, raise the standoff (note 3) or move the',
    f'   board away from the USB wall (note 4 window). The X ~{f(FB[1][0], 0)} boss sits under the probe wires and tie.',
    f'7. Length [D]: mouth {f(G_MOUTH, 1)} + XIAO overhang {f(GX - pe)} + board to J1 face {f(J1_FACE_KY - KY0)} + {f(GAP_J)} + grommet {f(IN_U)}',
    f'   = {f(L_IN, 0)}. At the listing\'s -2 the J1-to-grommet room is {f(GAP_J - 2)}.',
    f'8. Floor hole dia 3.2 for the M3 standoff screw: {f(bx(hy))} from the USB-end inner wall, CL {by(hx) - W_IN / 2:+.2f}. Under the',
    '   XIAO, which also half-covers the J1 screws: screw the board down, wire J1, fit the XIAO, then plug in the USB',
    '   cable. Seal the screw head under the floor (IP65).',
    '9. LED1 shows through the clear lid [S listing photo].',
    '10. Blocks LEAK_PLAN / LEAK_FRONT / LEAK_SECB carry board, parts, standoff and USB plug: move each as one.',
    '    Box figures are parameters at the top of build_leak.py: re-run with the measured box.',
]
for i, s in enumerate(NOTES):
    T(s, (NX, NY - i * 2.8), 1.4, lay='NOTES')
rect(msp, -46, -181, 262, 92, 'BORDER')      # gives dxf2pdf -a a margin to fit

# ------------------------------------------------------------------ PROBE ASSEMBLY (v4): free-standing on its bolt heads
P = json.load(open(PDUMP))
px0, py0, px1, py1 = [round(v, 1) for v in P['edge_bbox']]          # line width 0.05 rounded off: 131.0, 82.5 .. 166.0, 117.5 [M]
px0, py0, px1, py1 = 131.0, 82.5, 166.0, 117.5
assert all(abs(a - b) < 0.03 for a, b in zip((px0, py0, px1, py1), P['edge_bbox'])), P['edge_bbox']
PB, PR, PT = px1 - px0, 2.0, P['thickness']                         # [M] 35 square, corner radius 2, 1.6 thick
PF = {q['ref']: q for q in P['fps']}
BOLT = {r: (PF[r]['holes'][0]['pos'][1] - py0, PF[r]['holes'][0]['pos'][0] - px0) for r in ('E1', 'E2', 'E3', 'E4')}   # same turn as LEAK_PLAN
HOLE_D = PF['E1']['holes'][0]['drill']                              # [M] 8.4
AF, HEAD_H, NUT_H = 13.0, 5.3, 6.8                                  # hex across flats, head [S ISO 4017 table]; nut [S ISO 4032, Wuerth catalogue page 031098]
AC = AF / 0.8660254                                                 # [D] 15.01 across corners
WB, WS, WT = 16.0, 15.0, 1.6                                        # [S] washer OD: standard ISO 7089, small ISO 7092; thickness
RING_T, RING_OD = 0.8, 15.0                                         # [I] ring terminal, not bought
BOLT_L = 25.0                                                       # [Bill 12-22] M8 x 25 hex, two nuts, no probe box
zw1 = HEAD_H; zn1 = zw1 + WT; zw2 = zn1 + NUT_H; zp = zw2 + WT; zw3 = zp + PT; zr = zw3 + WT; ztip = HEAD_H + BOLT_L
ZTOP = {'E1': zr + RING_T + NUT_H, 'E4': zr + NUT_H}                # top face of the top nut
PX, PY = 8.0, -167.0                                                # top view: board corner on the sheet
EX, EZ = 98.0, -167.0                                               # elevation: board edge, floor line

def hexagon(m, c, lay, **kw):                                       # corners on +/-x, so the elevation shows three faces
    r = AC / 2
    poly(m, [(c[0] + r * a, c[1] + r * b) for a, b in ((1, 0), (.5, .8660254), (-.5, .8660254), (-1, 0), (-.5, -.8660254), (.5, -.8660254))], lay, close=True, **kw)

pt = doc.blocks.new('PROBE_PLAN')                                   # origin = board corner
k = 0.41421356
pt.add_lwpolyline([(PR, 0, 0), (PB - PR, 0, k), (PB, PR, 0), (PB, PB - PR, k), (PB - PR, PB, 0), (PR, PB, k), (0, PB - PR, 0), (0, PR, k)],
                  format='xyb', close=True, dxfattribs=A('PCB'))
for r_, c_ in BOLT.items():
    circ(pt, c_, HOLE_D / 2, 'PCB_HIDDEN'); circ(pt, c_, WS / 2, 'HARDWARE'); hexagon(pt, c_, 'HARDWARE'); circ(pt, c_, 4.0, 'HARDWARE')
r5 = PF['R5']['pos']; rx, ry = r5[1] - py0, r5[0] - px0 - 7.62 / 2      # R5 body centre; axial DIN0207, pitch 7.62 [M footprint]
rect(pt, rx - 1.25, ry - 3.15, rx + 1.25, ry + 3.15, 'PCB_PARTS')
for s_ in (-1, 1): line(pt, (rx, ry + s_ * 3.15), (rx, ry + s_ * 3.81), 'PCB_PARTS')
pe_ = doc.blocks.new('PROBE_ELEV')                                  # origin = board edge at the floor; E1 left, E4 right (E2, E3 behind)
rect(pe_, 0, zp, PB, zp + PT, 'PCB')
circ(pe_, (rx, zp + PT + 1.25), 1.25, 'PCB_PARTS')
def hexside(m, x, za, zb):
    rect(m, x - AC / 2, za, x + AC / 2, zb, 'HARDWARE')
    for s_ in (-1, 1): line(m, (x + s_ * AC / 4, za), (x + s_ * AC / 4, zb), 'HARDWARE')
for r_ in ('E1', 'E4'):
    x = BOLT[r_][0]
    hexside(pe_, x, 0, HEAD_H)
    rect(pe_, x - WB / 2, zw1, x + WB / 2, zn1, 'HARDWARE')
    hexside(pe_, x, zn1, zw2)
    rect(pe_, x - WS / 2, zw2, x + WS / 2, zp, 'HARDWARE')
    rect(pe_, x - WS / 2, zw3, x + WS / 2, zr, 'HARDWARE')
    hexside(pe_, x, ZTOP[r_] - NUT_H, ZTOP[r_])
    rect(pe_, x - 4.0, ZTOP[r_], x + 4.0, ztip, 'HARDWARE')
    for s_ in (-1, 1): line(pe_, (x + s_ * 3.3, ZTOP[r_]), (x + s_ * 3.3, ztip), 'HARDWARE', linetype='DASHEDTINY')
    line(pe_, (x, -1.5), (x, ztip + 1.5), 'CENTER')
msp.add_blockref('PROBE_PLAN', (PX, PY), dxfattribs=A('PCB'))
msp.add_blockref('PROBE_ELEV', (EX, EZ), dxfattribs=A('PCB'))

T('PROBE ASSEMBLY  top view  model 1:1 mm', (-41, -119), 2.2)
T('ELEVATION  (from the E1-E4 edge; E2 and E3 behind)', (EX - 26, -119), 2.2)
# ring terminals + cable, both views: sizes assumed, so in the ENVELOPE layer
ymid = PY + PB / 2
for r_ in ('E1', 'E2'):
    x, y = PX + BOLT[r_][0], PY + BOLT[r_][1]
    s_ = 1 if y < ymid else -1
    poly(msp, [(x - RING_OD / 2, y + 2), (x - 14, y + 2), (x - 14, y - 2), (x - RING_OD / 2, y - 2)], 'ENVELOPE', linetype='CONTINUOUS')
    rect(msp, x - 21, y - 1.6, x - 14, y + 1.6, 'ENVELOPE', linetype='CONTINUOUS')
    poly(msp, [(x - 21, y), (x - 25, y), (x - 33, ymid - s_ * 0.8), (x - 41, ymid - s_ * 0.8)], 'ENVELOPE', linetype='CONTINUOUS')
xe = EX + BOLT['E1'][0]
rect(msp, xe - RING_OD / 2, EZ + zr, xe + RING_OD / 2, EZ + zr + RING_T, 'ENVELOPE', linetype='CONTINUOUS')
rect(msp, xe - 14, EZ + zr, xe - RING_OD / 2, EZ + zr + RING_T, 'ENVELOPE', linetype='CONTINUOUS')
rect(msp, xe - 21, EZ + zr - 1.0, xe - 14, EZ + zr + 2.2, 'ENVELOPE', linetype='CONTINUOUS')
line(msp, (xe - 21, EZ + zr + 0.6), (xe - 27, EZ + zr + 0.6), 'ENVELOPE', linetype='CONTINUOUS')
T('to node J1', (-41, ymid + 2.0), 1.2)
T('ring + cable [I]', (EX - 20, EZ + zr + 3.4), 1.2)
for r_, (x, y) in BOLT.items():
    T(r_, (PX + x, PY + y), 1.5, al=TA.MIDDLE_CENTER)
T('R5', (PX + rx + 1.8, PY + ry - 0.6), 1.2)
T('E1 + E3 = side A,  E2 + E4 = side B', (PX, PY + PB + 1.6), 1.2)
hdim((PX + BOLT['E1'][0], PY), (PX + BOLT['E4'][0], PY), PY - 4, f(BOLT['E4'][0] - BOLT['E1'][0]))
hdim((PX, PY), (PX + PB, PY), PY - 8.5, f(PB))
vdim((PX + PB, PY + BOLT['E4'][1]), (PX + PB, PY + BOLT['E3'][1]), PX + PB + 5, f(BOLT['E3'][1] - BOLT['E4'][1]))
vdim((PX + PB, PY), (PX + PB, PY + PB), PX + PB + 11, f(PB))
# elevation: floor, heights, callouts
line(msp, (EX - 14, EZ), (EX + PB + 6, EZ), 'HARDWARE')
T('floor (concrete)', (EX + 10, EZ - 3.0), 1.2)
vdim((EX, EZ), (EX, EZ + zp), EX - 7, f'{f(zp)} to PCB')
vdim((xe - 4, EZ), (xe - 4, EZ + ztip), EX - 24, f'{f(ztip)} overall')
CALL = [(HEAD_H / 2, AC / 2, 1.6, f'M8 x {f(BOLT_L)} bolt, head {f(AF)} AF x {f(HEAD_H)}, on the floor'),
        (zw1 + WT / 2, WB / 2, 5.4, f'washer {f(WB)} OD x {f(WT)}'),
        (zn1 + NUT_H / 2, AC / 2, 9.6, f'lower nut {f(AF)} AF x {f(NUT_H)}'),
        (zw2 + WT / 2, WS / 2, 13.2, f'small washer {f(WS)} OD x {f(WT)}'),
        (zp + PT / 2, PB - BOLT['E4'][0], 16.0, f'probe PCB {f(PT)}'),
        (zw3 + WT / 2, WS / 2, 18.8, f'small washer {f(WS)} OD x {f(WT)}'),
        (zr + NUT_H / 2, AC / 2, 22.4, f'top nut (E1, E2: ring terminal under it)'),
        (ztip - 1.5, 4.0, 28.0, f'thread left: {f(ztip - ZTOP["E1"])} at E1, E2; {f(ztip - ZTOP["E4"])} at E3, E4')]
xq = EX + BOLT['E4'][0]
for zc_, half, zl, txt in CALL:
    lead((xq + half - 0.4, EZ + zc_), (EX + PB + 5.5, EZ + zl)); T(txt, (EX + PB + 6.2, EZ + zl - 0.6), 1.2)
W_REACH = lambda od: od / 2 + (8.4 - 8.0) / 2 + (HOLE_D - 8.0) / 2       # washer slid on the bolt, bolt slid in the hole [D]
TRACE_E2 = 8.24                                                     # [M probe_near.py] E2 centre to the edge of the E2 bottom-pad trace, top side
assert W_REACH(WS) < TRACE_E2 < W_REACH(WB)
PN = ['PROBE NOTES',
      'P1. leak_probe.kicad_pcb (sha256 af6a23ff...): 35 x 35 x 1.6 [M].',
      '    Free-standing on its four bolt heads, no box [Bill 12-22].',
      f'P2. M8 x {f(BOLT_L)} hex bolts, one batch, two nuts each [Bill]. Drawn at',
      '    nominal ISO sizes [S], not measured on the parts in hand.',
      f'P3. Washers on the PCB: {f(WS)} OD at most (small series, ISO 7092 /',
      f'    DIN 433). A {f(WB)} one can slide out to {f(W_REACH(WB))} from the bolt [D];',
      f'    on top of E2 the trace to its own bottom pad is at {f(TRACE_E2)} [M].',
      '    If those two touch, a loose nut at E2 no longer reads FAULT.',
      'P4. Never solder or bridge a top pad to its bottom pad, for the',
      '    same reason.',
      'P5. Ring terminals on E1 and E2 only, above the washer. Drawn',
      '    size [I]: not bought.',
      'P6. NOTHING HOLDS THE PROBE DOWN: moved or lifted, it reads DRY.',
      '    How it is held in place is not decided.']
for i, s in enumerate(PN):
    T(s, (186, -122 - i * 2.8), 1.4, lay='NOTES')

doc.saveas(OUT)
print(f'probe: PCB underside {zp:.2f}, tip {ztip:.2f}, top nut {ZTOP}, washer reach {W_REACH(WS):.2f}/{W_REACH(WB):.2f}')
print('saved', OUT)
print(f'GX {GX} GY {GY:.3f} board X {GX:.2f}..{GX + BL:.2f} Y {GY:.2f}..{GY + BW:.2f}')
print(f'USB centre Y {yc:.3f} Z {SO + USB_CZ:.3f}; cutout {CUT_W:.2f} x {CUT_H:.2f} Z {nb:.3f}..{nt:.3f}; plug X {pe - PLUG_L:.2f}..{pe:.2f}; overmold X {pe - OVM[1]:.2f}..{pe - OVM[0]:.2f}')
print(f'M3 hole X {bx(hy):.2f} Y {by(hx):.2f} (CL {by(hx) - W_IN / 2:+.2f})')
print(f'J1 face X {j1face:.2f}; gap to probe grommet {GAP_J:.3f}; probe grommet Y {gy:.2f} (CL {gy - W_IN / 2:+.2f}); LED X max {bx(LED_KY):.2f}')
print(f'XIAO top {SO + XIAO_TOP:.3f}; to lid {H_TOP - SO - XIAO_TOP:.3f}; SO max {D_BASE - 1.5 - USB_CZ - CUT_H / 2:.3f}; tie X {TIE_X - TIE_HEAD[0]:.2f}..{TIE_X:.2f}')
print('block entity counts', {b: len(doc.blocks.get(b)) for b in BLK.values()})
