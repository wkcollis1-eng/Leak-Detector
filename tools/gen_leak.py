"""Generate the Leak Detector Rev 1 KiCad 10 schematic (one node, one floor probe).

Run: python -I gen_leak.py <output_dir>
Adapted from Garage-Door-Controller/tools/gen_gdo.py (same symbol extraction and
placement helpers). Stock symbols are copied verbatim from the KiCad 10 libraries;
the XIAO symbol is drawn here with pin numbers that match WKC:XIAO_ESP32C3_Socketed
exactly (including its pad literally named "GPIO5" in position 4).

Re-running gives every symbol a fresh uuid4. Once a board exists, its footprints
link to these UUIDs: from then on edit the .kicad_sch and keep this script in step,
and never point <output_dir> at an existing project (it rewrites .kicad_pro).
Connectivity is checked by tools/netcheck.py against the exported netlist.
"""
import math, os, sys, uuid

LIB = "C:/Program Files/KiCad/10.0/share/kicad/symbols"
OUT = sys.argv[1]
PROJ = "leak_detector"
ROOT = str(uuid.uuid4())
U = lambda: str(uuid.uuid4())


def extract(libfile, name):
    t = open(f"{LIB}/{libfile}", encoding="utf-8").read()
    key = f'\n\t(symbol "{name}"\n'
    i = t.find(key)
    assert i >= 0, (libfile, name)
    i += 1
    depth, j, instr = 0, i, False
    while True:
        c = t[j]
        if c == '"' and t[j - 1] != "\\":
            instr = not instr
        elif not instr:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
        j += 1
    return t[i:j + 1]


def pins_of(block):
    """(number, x, y) for each pin, symbol coords (y up)."""
    import re
    out = []
    for m in re.finditer(r'\(pin \w+ \w+\s+\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s+\(length ([-\d.]+)\)(.*?)\(number "([^"]*)"', block, re.S):
        out.append((m.group(6), float(m.group(1)), float(m.group(2))))
    return out


STOCK = {
    "Device:R": ("Device.kicad_sym", "R"),
    "Device:C": ("Device.kicad_sym", "C"),
    "Device:LED": ("Device.kicad_sym", "LED"),
    "Connector:Screw_Terminal_01x02": ("Connector.kicad_sym", "Screw_Terminal_01x02"),
    "Mechanical:MountingHole_Pad": ("Mechanical.kicad_sym", "MountingHole_Pad"),
    "power:GND": ("power.kicad_sym", "GND"),
    "power:PWR_FLAG": ("power.kicad_sym", "PWR_FLAG"),
}

# ---- XIAO ESP32C3 symbol, pin numbers = WKC footprint pad names ----
# Pin names "D-pin GPIO" [S, Seeed XIAO ESP32C3 wiki pin table, as used in gen_gdo.py 2026-12-16]
XIAO_LEFT = [("1", "D0 IO2 strap", "bidirectional"), ("2", "D1 IO3 ADC1", "bidirectional"),
             ("3", "D2 IO4 ADC1", "bidirectional"), ("GPIO5", "D3 IO5", "bidirectional"),
             ("5", "D4 IO6", "bidirectional"), ("6", "D5 IO7", "bidirectional"),
             ("7", "D6 IO21", "bidirectional")]
XIAO_RIGHT = [("14", "5V", "power_in"), ("13", "GND", "power_in"), ("12", "3V3", "power_out"),
              ("11", "D10 IO10", "bidirectional"), ("10", "D9 IO9 strap", "bidirectional"),
              ("9", "D8 IO8 strap", "bidirectional"), ("8", "D7 IO20", "bidirectional")]


def eff(size=1.27, hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = "(hide yes) " if hide else ""
    return f"{h}(effects (font (size {size} {size})){j})"


def xiao_block():
    s = ['(symbol "leak_detector:XIAO_ESP32C3" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'(property "Reference" "U" (at 0 11.43 0) {eff()})',
         f'(property "Value" "XIAO_ESP32C3" (at 0 -11.43 0) {eff()})',
         f'(property "Footprint" "WKC:XIAO_ESP32C3_Socketed" (at 0 0 0) {eff(hide=True)})',
         f'(property "Datasheet" "" (at 0 0 0) {eff(hide=True)})',
         f'(property "Description" "Seeed XIAO ESP32C3 on 2x 1x07 sockets; pad numbers match WKC footprint" (at 0 0 0) {eff(hide=True)})',
         '(symbol "XIAO_ESP32C3_0_1" (rectangle (start -15.24 10.16) (end 15.24 -10.16) (stroke (width 0.254) (type default)) (fill (type background))))',
         '(symbol "XIAO_ESP32C3_1_1"']
    for k, (num, name, typ) in enumerate(XIAO_LEFT):
        y = 7.62 - 2.54 * k
        s.append(f'(pin {typ} line (at -20.32 {y:g} 0) (length 5.08) (name "{name}" {eff()}) (number "{num}" {eff()}))')
    for k, (num, name, typ) in enumerate(XIAO_RIGHT):
        y = 7.62 - 2.54 * k
        s.append(f'(pin {typ} line (at 20.32 {y:g} 180) (length 5.08) (name "{name}" {eff()}) (number "{num}" {eff()}))')
    s.append(")) ")
    return "\n".join(s)


def subblocks(b, base):
    out, pos = [], 0
    while True:
        i = b.find(f'(symbol "{base}_', pos)
        if i < 0:
            return out
        depth, j, instr = 0, i, False
        while True:
            c = b[j]
            if c == '"':
                instr = not instr
            elif not instr:
                depth += (c == "(") - (c == ")")
                if depth == 0:
                    break
            j += 1
        out.append(b[i:j + 1])
        pos = j


def flatten(f, n):
    import re
    b = extract(f, n)
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if not m:
        return b
    base = m.group(1)
    bb = flatten(f, base)
    subs = [x.replace(f'(symbol "{base}_', f'(symbol "{n}_', 1) for x in subblocks(bb, base)]
    b = b.replace(m.group(0), "")
    k = b.rstrip().rfind(")")
    return b[:k] + "\n" + "\n".join(subs) + "\n)"


BLOCKS = {}
for lid, (f, n) in STOCK.items():
    b = flatten(f, n)
    BLOCKS[lid] = b.replace(f'(symbol "{n}"', f'(symbol "{lid}"', 1)
BLOCKS["leak_detector:XIAO_ESP32C3"] = xiao_block()
PINS = {lid: pins_of(b) for lid, b in BLOCKS.items()}

items = []          # schematic body items
pinpos = {}         # (ref, pin) -> (x, y)


def rot(px, py, a):
    r = math.radians(a)
    return (px * math.cos(r) - py * math.sin(r), px * math.sin(r) + py * math.cos(r))


def place(lid, ref, value, x, y, a=0, fp="", fields=None, dnp=False, power=False, tx=(3.0, -1.5, 3.0, 1.5, "left"), ta=0, bom=True):
    rdx, rdy, vdx, vdy, tj = tx
    props = [f'(property "Reference" "{ref}" (at {x + rdx:g} {y + rdy:g} {ta}) {eff(hide=power, justify=tj)})',
             f'(property "Value" "{value}" (at {x + vdx:g} {y + vdy:g} {ta}) {eff(justify=tj)})',
             f'(property "Footprint" "{fp}" (at {x:g} {y:g} 0) {eff(hide=True)})',
             f'(property "Datasheet" "" (at {x:g} {y:g} 0) {eff(hide=True)})']
    for k, v in (fields or {}).items():
        props.append(f'(property "{k}" "{v}" (at {x:g} {y:g} 0) {eff(hide=True)})')
    pins = []
    for num, px, py in PINS[lid]:
        rx, ry = rot(px, py, a)
        pinpos[(ref, num)] = (round(x + rx, 2), round(y - ry, 2))
        pins.append(f'(pin "{num}" (uuid "{U()}"))')
    items.append(f'(symbol (lib_id "{lid}") (at {x:g} {y:g} {a}) (unit 1) (exclude_from_sim no) '
                 f'(in_bom {"no" if power or not bom else "yes"}) (on_board {"no" if power else "yes"}) (dnp {"yes" if dnp else "no"}) (uuid "{U()}")\n'
                 + "\n".join(props) + "\n" + "\n".join(pins) +
                 f'\n(instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')


pwr_n = [0]


def power(lid, at, a=0, tx=(3.0, -1.5, 3.0, 1.5, "left")):
    pwr_n[0] += 1
    place(lid, f"#PWR{pwr_n[0]:02d}" if "FLAG" not in lid else f"#FLG{pwr_n[0]:02d}",
          lid.split(":")[1], at[0], at[1], a=a, power=True, tx=tx)


def label(name, at, a=0):
    j = "left" if a == 0 else "right"
    items.append(f'(label "{name}" (at {at[0]:g} {at[1]:g} {a}) (fields_autoplaced yes) {eff(justify=j + " bottom")} (uuid "{U()}"))')


def wire(p, q):
    items.append(f'(wire (pts (xy {p[0]:g} {p[1]:g}) (xy {q[0]:g} {q[1]:g})) (stroke (width 0) (type default)) (uuid "{U()}"))')


def stub(ref, pin, dx, dy, name):
    """Wire from a pin end out by (dx,dy) and put a net label there."""
    p = pinpos[(ref, pin)]
    q = (round(p[0] + dx, 2), round(p[1] + dy, 2))
    wire(p, q)
    label(name, q, 180 if dx < 0 else 0)


def gnd(ref, pin, dy=2.54):
    """Short wire down from a pin end to a GND symbol."""
    p = pinpos[(ref, pin)]
    q = (p[0], round(p[1] + dy, 2))
    wire(p, q)
    power("power:GND", q)


def ends(ref):
    """(top, bottom) pin numbers of a vertical 2-pin part."""
    a, b = pinpos[(ref, "1")], pinpos[(ref, "2")]
    return ("1", "2") if a[1] < b[1] else ("2", "1")


def lr(ref):
    """(left, right) pin numbers of a horizontal 2-pin part."""
    a, b = pinpos[(ref, "1")], pinpos[(ref, "2")]
    return ("1", "2") if a[0] < b[0] else ("2", "1")


def noconnect(ref, pin):
    x, y = pinpos[(ref, pin)]
    items.append(f'(no_connect (at {x:g} {y:g}) (uuid "{U()}"))')


def text(s, x, y, size=1.27):
    s = s.replace('"', "'").rstrip("\n").replace("\n", "\\n")
    items.append(f'(text "{s}" (exclude_from_sim no) (at {x:g} {y:g} 0) {eff(size, justify="left top")} (uuid "{U()}"))')


R_FP = "Resistor_THT:R_Axial_DIN0204_L3.6mm_D1.6mm_P5.08mm_Horizontal"     # RNMF14 metal film, 3.3 mm body
R_FP_CF = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"  # CF14 carbon film, 6.3 mm body
C_FP = "Capacitor_THT:C_Disc_D3.8mm_W2.6mm_P2.50mm"
STOCK_NC = "stock not confirmed"
BOUGHT = "in DigiKey purchase history, count not confirmed"
# 2026-12-21: parts re-picked from the owner's DigiKey history (kicad-lib parts/PARTS.md).
# R5 was 1M in 7094e9d; no 1M was ever bought, so R5 = 100k (owner confirmed 100k on hand).
# R4 was 100R (never bought) -> 1k CF14. J1 was a 3.5 mm block -> Phoenix 5442756 (bought).
# BZ1 has never been bought: DNP until one is.
# 2026-12-21 (owner): buzzer BZ1 and its 1k R4 removed; D10 now drives a status LED (heartbeat idle,
# fast flash on fault or leak). J2 pin header replaced by two M8 bolt electrodes, heads down, 25 mm c-c.

# ================= NODE ENCLOSURE (beside the outlet) =================
# ---------------- MCU ----------------
place("leak_detector:XIAO_ESP32C3", "U1", "XIAO ESP32C3", 114.3, 76.2, fp="WKC:XIAO_ESP32C3_Socketed",
      tx=(0, -12.7, 0, 12.7, None),
      fields={"MPN": f"Seeed 113991054 (XIAO ESP32C3) - board choice not yet confirmed by owner; sockets PPPC071LFBN-RC x2",
              "Power": "USB-C on the XIAO, from a wall adapter a few inches away"})
stub("U1", "GPIO5", -7.62, 0, "PROBE_DRIVE")   # D3 = GPIO5: not a strapping pin, ADC2 unused
# D1 = GPIO3 = ADC1_CH3 (ADC2 is unreliable on the C3): wired straight from the R2/R3/C1 node below
stub("U1", "11", 7.62, 0, "LED")               # D10 = GPIO10: not a strapping pin
for p in ("1", "3", "5", "6", "7", "8", "9", "10", "12", "14"):
    noconnect("U1", p)
pg = pinpos[("U1", "13")]
wire(pg, (pg[0] + 7.62, pg[1]))
power("power:GND", (pg[0] + 7.62, pg[1]), a=90, tx=(0, -2.5, 6.0, 0, "left"))
wire((pg[0] + 3.81, pg[1]), (pg[0] + 3.81, pg[1] - 5.08))
power("power:PWR_FLAG", (pg[0] + 3.81, pg[1] - 5.08), tx=(3.0, -1.5, 1.5, -3.5, "left"))
items.append(f'(junction (at {pg[0] + 3.81:g} {pg[1]:g}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
text("U1 D2 (GPIO4, ADC1) is spare: a second probe channel\\nrepeats R1-R3/C1 on it and D4 (GPIO6) as its drive.", 93.98, 93.98)

# ---------------- Probe drive: PROBE_DRIVE -> R1 1k -> PROBE_A (J1.1) ----------------
place("Device:R", "R1", "1k", 45.72, 50.8, a=90, fp=R_FP_CF, tx=(0, -3.2, 0, 3.2, None),
      fields={"MPN": f"CF14JT1K00 - {BOUGHT}", "Role": "series: limits GPIO current from ESD/miswire on the 4 ft cable"})
l, r = lr("R1")
stub("R1", l, -5.08, 0, "PROBE_A")
stub("R1", r, 5.08, 0, "PROBE_DRIVE")

# ---------------- Probe sense: PROBE_B (J1.2) -> R2 1k -> PROBE_SENSE; R3 100k + C1 10nF to GND ----------------
place("Device:R", "R2", "1k", 45.72, 71.12, a=90, fp=R_FP_CF, tx=(0, -3.2, 0, 3.2, None),
      fields={"MPN": f"CF14JT1K00 - {BOUGHT}", "Role": "series: limits ADC-pin current from ESD/miswire on the 4 ft cable"})
l, r = lr("R2")
stub("R2", l, -5.08, 0, "PROBE_B")
pr2 = pinpos[("R2", r)]
place("Device:R", "R3", "100k", 58.42, 78.74, fp=R_FP,
      fields={"MPN": "RNMF14FTC100K - on hand (owner, 2026-12-21)", "Role": "sense pull-down: divider bottom against R5 (dry) or water (wet)"})
place("Device:C", "C1", "10nF", 68.58, 78.74, fp=C_FP,
      fields={"MPN": f"Vishay K103K10X7RF53L2 (10 nF 50 V X7R) - {BOUGHT}", "Role": "ADC hold: SAR sample cap charges from a ~50k source"})
t3, b3 = ends("R3")
t1, b1 = ends("C1")
n3, n1 = pinpos[("R3", t3)], pinpos[("C1", t1)]
y = pr2[1]
wire(pr2, (n1[0], y))
wire((n3[0], y), n3)
wire((n1[0], y), n1)
items.append(f'(junction (at {n3[0]:g} {y:g}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
items.append(f'(junction (at {n1[0]:g} {y:g}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
wire((n1[0], y), pinpos[("U1", "2")])
assert pinpos[("U1", "2")][1] == y, "R2 row must line up with U1 D1"
label("PROBE_SENSE", (n1[0] + 5.08, y), 0)
gnd("R3", b3)
gnd("C1", b1)

# ---------------- Cable terminal at the node ----------------
place("Connector:Screw_Terminal_01x02", "J1", "PROBE CABLE", 35.56, 60.96,
      fp="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1-2-3.81_1x02_P3.81mm_Horizontal",
      fields={"MPN": f"Phoenix Contact 5442756 (2P 3.81 mm side entry) - {BOUGHT}", "Pins": "1 PROBE_A (drive) / 2 PROBE_B (sense)",
              "Cable": "2-wire 24 AWG, ~4 ft (owner, 2026-12-21)"})
for pin, net in (("1", "PROBE_A"), ("2", "PROBE_B")):
    stub("J1", pin, -7.62, 0, net)

# ---------------- Status LED: LED -> R4 47R -> LED1 LTL-4231N -> GND (active high) ----------------
# Heartbeat at idle, fast flash on FAULT or WET (firmware). A stuck-on or dark LED = firmware not running.
place("Device:R", "R4", "47", 154.94, 71.12, fp=R_FP_CF,
      fields={"MPN": "CF14JT47R0 (5 %) - NOT on hand: buy; availability not checked",
              "Role": "LED current limit, max brightness inside the 30 mA DC rating: R alone holds 26.6 mA worst case [D: (3.3-2.05)/47]; ~15-19 mA typical [I: pin resistance]"})
t4, b4 = ends("R4")
stub("R4", t4, 0, -2.54, "LED")
place("Device:LED", "LED1", "LTL-4231N", 154.94, 83.82, a=90, ta=90, fp="LED_THT:LED_D3.0mm",
      tx=(3.81, -1.27, 3.81, 1.27, "right"),
      fields={"MPN": f"Lite-On LTL-4231N green 3 mm diffused - {BOUGHT}",
              "Ratings": "30 mA DC, 120 mW, VF 2.1 typ / 2.6 max at 20 mA [S: Lite-On BNS-OD-C131/A4 p.2]"})
ta_, tk_ = ends("LED1")
assert ta_ == "2", "LED anode (pin 2) must be on top, toward R4"
p4, pa = pinpos[("R4", b4)], pinpos[("LED1", ta_)]
wire(p4, (p4[0], pa[1]))
wire((p4[0], pa[1]), pa)
gnd("LED1", tk_)

# ================= PROBE ENCLOSURE (on the floor at the condensate pump) =================
for ref, x, net in (("E1", 55.88, "PROBE_A"), ("E2", 81.28, "PROBE_B")):
    place("Mechanical:MountingHole_Pad", ref, "M8 BOLT", x, 127.0, fp="MountingHole:MountingHole_8.4mm_M8_Pad",
          tx=(3.0, -2.0, 3.0, 0.5, "left"),
          fields={"MPN": "M8 bolt from owner's stock, both from the same batch (two metals make a battery) - on hand (owner, 2026-12-21)",
                  "Mount": "head down through the enclosure floor, head touching the concrete; washer + ring terminal + nut inside; 25 mm c-c; silicone the hole"})
    stub(ref, "1", 0, 2.54, net)
place("Device:R", "R5", "100k", 104.14, 134.62, fp=R_FP,
      fields={"MPN": "RNMF14FTC100K - on hand (owner, 2026-12-21)", "Role": "END-OF-LINE: dry probe reads ~1.63 V, open cable ~0 V. Solder across the two ring terminals inside the box. Was 1M in 7094e9d"})
t5, b5 = ends("R5")
stub("R5", t5, 0, -2.54, "PROBE_A")
stub("R5", b5, 0, 2.54, "PROBE_B")

# ---------------- enclosure frames (graphic only) ----------------
def box(x1, y1, x2, y2, title):
    items.append(f'(rectangle (start {x1:g} {y1:g}) (end {x2:g} {y2:g}) (stroke (width 0.254) (type dash)) (fill (type none)) (uuid "{U()}"))')
    text(title, x1 + 1.27, y1 + 1.27, 1.5)


box(10.16, 35.56, 170.18, 106.68, "NODE ENCLOSURE - within a few inches of the outlet, USB-C powered")
box(40.64, 119.38, 121.92, 152.4, "PROBE ENCLOSURE - on the floor beside the condensate pump")
text("J1 to E1/E2: the ~4 ft 2-wire 24 AWG cable (PROBE_A, PROBE_B).\\nThe nets are joined by the cable, not by a PCB trace.", 10.16, 110.49)

# ---------------- notes ----------------
NOTE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "leak_notes.txt"), encoding="utf-8").read()
text(NOTE, 180.34, 35.56, 1.0)

head = (f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid "{ROOT}") (paper "A3")\n'
        '(title_block (title "Leak Detector Rev 1 - condensate pump floor probe, XIAO ESP32C3")'
        ' (date "2026-12-21") (rev "1 - UNBUILT") (company "WKC")'
        ' (comment 1 "Pulsed drive D3, sense D1 (ADC1), status LED D10")'
        ' (comment 2 "End-of-line 100k at the probe: open cable is a fault, never dry")'
        ' (comment 3 "Thresholds [I] until the condensate and tap-water tests are run")'
        ' (comment 4 "Tags [S] [D] [I] [M]"))\n'
        '(lib_symbols\n' + "\n".join(BLOCKS.values()) + '\n)\n')
tail = '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n'
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, f"{PROJ}.kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
    f.write(head + "\n".join(items) + tail)
with open(os.path.join(OUT, f"{PROJ}.kicad_pro"), "w", encoding="utf-8", newline="\n") as f:
    f.write('{\n  "meta": {"filename": "%s.kicad_pro", "version": 3}\n}\n' % PROJ)
os.makedirs(os.path.join(OUT, "lib"), exist_ok=True)
xb = BLOCKS["leak_detector:XIAO_ESP32C3"].replace('(symbol "leak_detector:XIAO_ESP32C3"', '(symbol "XIAO_ESP32C3"', 1)
NL = "\n"
with open(os.path.join(OUT, "lib", "leak_detector.kicad_sym"), "w", encoding="utf-8", newline=NL) as f:
    f.write('(kicad_symbol_lib (version 20251024) (generator "gen_leak") (generator_version "10.0")' + NL + xb + NL + ')' + NL)
with open(os.path.join(OUT, "sym-lib-table"), "w", encoding="utf-8", newline=NL) as f:
    f.write('(sym_lib_table' + NL + '  (version 7)' + NL +
            '  (lib (name "leak_detector")(type "KiCad")(uri "${KIPRJMOD}/lib/leak_detector.kicad_sym")(options "")(descr "Leak detector project symbols"))'
            + NL + ')' + NL)
print("wrote", OUT, len(items), "items")
