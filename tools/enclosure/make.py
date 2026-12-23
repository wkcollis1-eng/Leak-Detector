"""Regenerate enclosure/leak_in_box.dxf and .pdf from the two KiCad boards.

    python tools/enclosure/make.py BUILD_DIR

Writes everything into BUILD_DIR and never touches enclosure/: look at the new PDF first, then copy the DXF and PDF over.
Needs the packages in requirements.txt, KiCad 10 and LibreCAD (set KICAD_BIN or LIBRECAD if they are installed elsewhere).

Steps: dump.py (board outline, holes, positions) -> kicad-cli (one 3D model per part) -> sil_leak.py (part outlines)
-> build_leak.py (the DXF) -> LibreCAD (the PDF).
The box, standoff and M8 hardware sizes are parameters in build_leak.py. After a board change, check the [M] figures there
too: they were read off the board and its 3D models and do not follow it on their own.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KICAD_DIR = HERE.parents[1] / 'kicad'
KICAD_BIN = Path(os.environ.get('KICAD_BIN', 'C:/Program Files/KiCad/10.0/bin'))
LIBRECAD = os.environ.get('LIBRECAD', 'C:/Program Files/LibreCAD/LibreCAD.exe')
PARTS = ['U1', 'J1', 'LED1', 'C1', 'R1', 'R2', 'R3', 'R4']


def run(cwd, *cmd):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise SystemExit(f'FAILED ({r.returncode}): {" ".join(map(str, cmd))}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}')


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    out = Path(sys.argv[1]).resolve()
    if out == (KICAD_DIR.parent / 'enclosure').resolve():
        raise SystemExit('BUILD_DIR must not be enclosure/')
    (out / 'glb').mkdir(parents=True, exist_ok=True)
    node, probe = KICAD_DIR / 'leak_detector.kicad_pcb', KICAD_DIR / 'probe' / 'leak_probe.kicad_pcb'
    kpy, cli = KICAD_BIN / 'python.exe', KICAD_BIN / 'kicad-cli.exe'

    made = [out / n for n in ('dump.json', 'probe_dump.json', 'sil.json', 'leak_in_box.dxf', 'leak_in_box.pdf')]
    made += [out / 'glb' / f'{r}.glb' for r in PARTS]
    for p in made:                      # a leftover from an earlier run must not pass for this one's output
        p.unlink(missing_ok=True)

    run(out, kpy, HERE / 'dump.py', node, 'dump.json')
    run(out, kpy, HERE / 'dump.py', probe, 'probe_dump.json')
    for r in PARTS:
        run(out, cli, 'pcb', 'export', 'glb', '--component-filter', r, '--no-board-body', '--subst-models', '-f', '-o', f'glb/{r}.glb', node)
    run(out, sys.executable, '-B', HERE / 'sil_leak.py')
    run(out, sys.executable, '-B', HERE / 'build_leak.py', 'sil.json', 'dump.json', 'probe_dump.json', 'leak_in_box.dxf')
    run(out, LIBRECAD, 'dxf2pdf', '-a', '-p', '594x420', '-o', 'leak_in_box.pdf', 'leak_in_box.dxf')

    missing = [str(p) for p in made if not p.is_file() or not p.stat().st_size]
    if missing:
        raise SystemExit(f'FAILED: not written: {missing}')
    print('OK:', out / 'leak_in_box.dxf', 'and .pdf')


if __name__ == '__main__':
    main()
