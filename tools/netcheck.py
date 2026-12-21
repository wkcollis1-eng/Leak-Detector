"""Compare the exported KiCad netlist against the intended connectivity (R3: structural, not by eye).

Run: kicad-cli sch export netlist -o net.net leak_detector.kicad_sch
     python -I netcheck.py net.net        -> exit 0 only if every net matches exactly
"""
import re, sys
sys.stdout.reconfigure(encoding="utf-8")
t = open(sys.argv[1], encoding="utf-8").read()
nets = {}
for blk in re.split(r"\n\t\t\(net\n", t.split("(nets", 1)[1])[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    nodes = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk)
    nets[name.lstrip("/")] = sorted(f"{r}.{p}" for r, p in nodes)

# Two-pin passives: which pin lands where depends on rotation, so R/C pins compare as R1.x.
INTENT = {
    "PROBE_A": ["J1.1", "J2.1", "R1.x", "R5.x"],
    "PROBE_B": ["J1.2", "J2.2", "R2.x", "R5.x"],
    "PROBE_DRIVE": ["R1.x", "U1.GPIO5"],          # XIAO D3 = GPIO5
    "PROBE_SENSE": ["C1.x", "R2.x", "R3.x", "U1.2"],  # XIAO D1 = GPIO3 = ADC1_CH3
    "BUZZ": ["R4.x", "U1.11"],                    # XIAO D10 = GPIO10
    "GND": ["BZ1.?", "C1.x", "R3.x", "U1.13"],
}
UNNAMED = [["BZ1.?", "R4.x"]]                     # R4 -> piezo
norm = lambda L: sorted(re.sub(r"^((?:R|C)\d+)\.\d", r"\1.x", re.sub(r"^(BZ\d+)\.\d", r"\1.?", s)) for s in L)
bad = 0
for n, want in INTENT.items():
    got = nets.get(n)
    ok = got is not None and norm(got) == sorted(want)
    bad += not ok
    print(("OK  " if ok else "BAD ") + n.ljust(12), got)
rest = [v for k, v in nets.items() if k not in INTENT and not k.startswith("unconnected")]
for want in UNNAMED:
    ok = sum(norm(v) == sorted(want) for v in rest) == 1
    bad += not ok
    print(("OK  " if ok else "BAD ") + "unnamed".ljust(12), want)
extra = [k for k, v in nets.items() if k not in INTENT and not k.startswith("unconnected")
         and not any(norm(v) == sorted(w) for w in UNNAMED)]
bad += len(extra)
for k in extra:
    print("BAD unexpected net", k, nets[k])
# The BZ1 pins must be split one to GND, one to R4 (not both on one net).
bz = [k for k, v in nets.items() for s in v if s.startswith("BZ1.")]
if len(set(bz)) != 2:
    bad += 1
    print("BAD BZ1 pins not on two distinct nets:", bz)
nc = sorted(k for k in nets if k.startswith("unconnected"))
print("no-connect nets:", len(nc))
print("total nets:", len(nets), "| mismatches:", bad)
sys.exit(1 if bad else 0)
