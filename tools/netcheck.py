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
# E1, E2 (M8 bolt electrodes) and R5 (end-of-line) sit at the probe, not on the PCB: since the owner's
# 2026-12-21 17:24 save they are "Exclude from board", and kicad-cli leaves them out of the netlist, so
# this check cannot see R5 across the probe any more - that is the README's job and a bench test's.
# J1 pins as on the PCB (owner, 2026-12-21): pin 1 = PROBE_B (sense side), pin 2 = PROBE_A (drive side).
INTENT = {
    "PROBE_A": ["J1.2", "R1.x"],
    "PROBE_B": ["J1.1", "R2.x"],
    "PROBE_DRIVE": ["R1.x", "U1.GPIO5"],          # XIAO D3 = GPIO5
    "PROBE_SENSE": ["C1.x", "R2.x", "R3.x", "U1.2"],  # XIAO D1 = GPIO3 = ADC1_CH3
    "LED": ["R4.x", "U1.11"],                     # XIAO D10 = GPIO10 (was BUZZ until 2026-12-21)
    "GND": ["C1.x", "LED1.1", "R3.x", "U1.13"],     # LED1 pin 1 = cathode: polarity is checked
}
UNNAMED = [["LED1.2", "R4.x"]]                    # R4 -> LED anode
norm = lambda L: sorted(re.sub(r"^((?:R|C)\d+)\.\d", r"\1.x", s) for s in L)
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
nc = sorted(k for k in nets if k.startswith("unconnected"))
print("no-connect nets:", len(nc))
print("total nets:", len(nets), "| mismatches:", bad)
sys.exit(1 if bad else 0)
