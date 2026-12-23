"""Silhouettes + visible/hidden split for the Leak Detector Rev 1 board (2026-12-21, adapted from Garage GDO sil_gdo.py), three views.

Run by make.py. Inputs: glb/*.glb (kicad-cli, one per ref, --no-board-body), dump.json (pcbnew).
Output: sil.json  {view: {groups: [{name, cat, ref, runs: [{vis, pts}]}], ext: {...}}}
Frame: KiCad mm, x east, y south (KiCad down), z up from the board BOTTOM face (board top = 1.6).
Views:  plan    (u, v) = (x, -y)        nearer = higher z
        elev_n  (u, v) = (x, z)         looking north from the south side; nearer = larger y
        elev_w  (u, v) = (-y, z)        looking west from the east side (north to the right); nearer = larger x
Method: per group, rasterise projected triangles (PIL, RES mm/px), trace with contourpy, RDP-simplify.
Visibility: painter's ID map (triangles sorted far -> near by centroid depth); a contour point is visible
when its group owns a pixel within R_VIS px of it.
"""
import json, sys, math
import numpy as np
from PIL import Image, ImageDraw
import contourpy
sys.path.insert(0, '.')
from glbload import load

RES = 0.02          # mm per pixel
R_VIS = 2           # px neighbourhood for the visibility test
RDP_TOL = 0.02      # mm
BT = 1.6            # board thickness [M design settings, dump.json]

dump = json.load(open('dump.json'))
E = dump['edges'][0]
X0, Y0 = E['start']; X1, Y1 = E['end']           # Edge.Cuts rect centreline

# ---- groups for the Leak Detector Rev 1 board, 2026-12-22 (board save 15:59, sha256 e5ee42a4...)
# Off-board parts R5, E1, E2 (at the probe) are left out [Bill 2026-12-21 "ignore the off board components"].
# The mounting-hole footprint (H1) carries an M3 screw + 10 mm hex spacer model: NOT drawn; build_leak.py draws
# the standoff at its own height.
# J1: Bill's board now carries the real GCT model (tbc05-02-1-g-g.stp); the TE and Phoenix models are hidden.
# (v2, 12-21, drew the Phoenix MPT as a stand-in.)
# USB-C plug: Bill added the cable STEP to U1 (node 39, the same model the GDO uses), so it is drawn where his board
# puts it. Its centre is 0.145 above the XIAO mouth centre and 0.024 off in x [M ext.py]. Not the cable in hand.
# (v2 borrowed the GDO board's export and moved it here.)
GROUPS = [
    ('XIAO (U1, C3 model)',  'MODULES', 'U1', '=>[0:1:1:5]'),
    ('USB-C plug',          'PLUG',    'U1', '=>[0:1:1:39]'),
    ('U1 sockets',          'PARTS',   'U1', '=>[0:1:1:3]'),
    ('U1 headers',          'PARTS',   'U1', '=>[0:1:1:37]'),
] + [(r, 'PARTS', r, None) for r in ('J1', 'LED1', 'C1', 'R1', 'R2', 'R3', 'R4')]

tri = {}
for name, cat, ref, key in GROUPS:
    prims = load(f'glb/{ref}.glb')
    keys = {nm.split('/')[3] for nm, _ in prims}
    if key is not None and key not in keys:
        raise SystemExit(f'{ref}: node {key} not in {sorted(keys)}')
    sel = [t for nm, t in prims if key is None or nm.split('/')[3] == key]
    if name.startswith('XIAO'):
        a = np.concatenate([t.reshape(-1, 3) for t in sel])
        assert abs(a[:, 2].min() - 12.595) < 0.01 and abs(a[:, 2].max() - 16.805) < 0.01, (a[:, 2].min(), a[:, 2].max())
    t = np.concatenate(sel)
    if cat == 'PLUG':
        t = t[t[..., 1].min(1) > 51.97]         # plug + strain relief only, as in the GDO (20.7 there + 31.27)
    t = np.unique(np.round(t, 5).reshape(len(t), 9), axis=0).reshape(-1, 3, 3)
    tri[name] = t

def prism(x0, y0, x1, y1, z0, z1):
    v = np.array([(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], float)
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return v[np.array(F)]
tri['board'] = prism(X0, Y0, X1, Y1, 0.0, BT)
GROUPS.insert(0, ('board', 'BOARD', 'board', None))

VIEWS = {
    'plan':  (lambda p: np.stack([p[..., 0], -p[..., 1]], -1), lambda p: p[..., 2]),
    # front: viewer on the -x (KiCad) side = box near long wall, looking +x; u = KiCad y (box length, USB end left)
    'front': (lambda p: np.stack([p[..., 1], p[..., 2]], -1), lambda p: -p[..., 0]),
    # sec_b: cut just in front of J1 and LED1 (both excluded), looking toward the USB end; u = KiCad x (box width).
    'sec_b': (lambda p: np.stack([p[..., 0], p[..., 2]], -1), lambda p: p[..., 1]),
}
EXCL = {'sec_b': {'J1', 'LED1'}}

def rdp(P, tol):
    if len(P) < 3: return P
    keep = np.zeros(len(P), bool); keep[0] = keep[-1] = True
    st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop()
        if b <= a + 1: continue
        d = P[b] - P[a]; L = math.hypot(*d)
        seg = P[a + 1:b] - P[a]
        dist = np.abs(seg[:, 0] * d[1] - seg[:, 1] * d[0]) / L if L > 0 else np.hypot(seg[:, 0], seg[:, 1])
        i = int(np.argmax(dist))
        if dist[i] > tol:
            k = a + 1 + i; keep[k] = True; st += [(a, k), (k, b)]
    return P[keep]

out = {}
ONLY = sys.argv[1] if len(sys.argv) > 1 else None
for vname, (proj, near) in VIEWS.items():
    if ONLY and vname != ONLY: continue
    VT = {n: t for n, t in tri.items() if n not in EXCL.get(vname, ())}
    uv = {n: proj(t) for n, t in VT.items()}
    allp = np.concatenate([q.reshape(-1, 2) for q in uv.values()])
    u0, v0 = allp.min(0) - 0.5; u1, v1 = allp.max(0) + 0.5
    W, H = int(math.ceil((u1 - u0) / RES)) + 1, int(math.ceil((v1 - v0) / RES)) + 1
    def topx(q): return np.stack([(q[..., 0] - u0) / RES, (v1 - q[..., 1]) / RES], -1)
    # painter's ID map over every group's triangles
    gid = {n: i + 1 for i, (n, *_r) in enumerate(GROUPS)}
    recs = []
    for n, t in VT.items():
        q = topx(uv[n]); dep = near(t).mean(1)
        area = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1]))
        ok = area > 1e-9
        recs += [(d, gid[n], qq) for d, qq in zip(dep[ok], q[ok])]
    recs.sort(key=lambda r: r[0])
    idimg = Image.new('I', (W, H), 0); dr = ImageDraw.Draw(idimg)
    for _, g, qq in recs:
        pts = [tuple(p) for p in qq]; dr.polygon(pts, fill=g, outline=g)
    ID = np.array(idimg)
    groups = []
    for n, cat, ref, _k in GROUPS:
        if n not in VT: continue
        q = topx(uv[n]).reshape(-1, 3, 2)
        c0 = np.floor(q.reshape(-1, 2).min(0)).astype(int) - 3; c1 = np.ceil(q.reshape(-1, 2).max(0)).astype(int) + 3
        m = Image.new('L', tuple(c1 - c0), 0); md = ImageDraw.Draw(m)
        for qq in q:
            pts = [tuple(p - c0) for p in qq]; md.polygon(pts, fill=1, outline=1)
        M = np.array(m, float)
        lines = contourpy.contour_generator(z=M, line_type=contourpy.LineType.Separate).lines(0.5)
        runs = []
        for ln in lines:
            if len(ln) < 4: continue
            pxp = ln + c0                                   # full-view pixel coords (col, row)
            cc = np.clip(np.round(pxp).astype(int), 0, [W - 1, H - 1])
            vis = np.array([(ID[max(r - R_VIS, 0):r + R_VIS + 1, max(c - R_VIS, 0):c + R_VIS + 1] == gid[n]).any() for c, r in cc])
            mmp = np.c_[u0 + pxp[:, 0] * RES, v1 - pxp[:, 1] * RES]
            # split into runs of equal visibility; absorb runs shorter than 0.15 mm into their neighbour
            cuts = [0] + [i for i in range(1, len(vis)) if vis[i] != vis[i - 1]] + [len(vis)]
            segs = [[vis[a], a, b] for a, b in zip(cuts[:-1], cuts[1:])]
            def seglen(s): p = mmp[s[1]:min(s[2] + 1, len(mmp))]; return np.hypot(*np.diff(p, axis=0).T).sum() if len(p) > 1 else 0
            changed = True
            while changed and len(segs) > 1:
                changed = False
                for i, s in enumerate(segs):
                    if seglen(s) < 0.15:
                        j = i - 1 if i > 0 else i + 1
                        a, b = min(segs[i][1], segs[j][1]), max(segs[i][2], segs[j][2])
                        segs[j] = [segs[j][0], a, b]; del segs[i]; changed = True; break
            for v_, a, b in segs:
                p = mmp[a:min(b + 1, len(mmp))]
                if len(p) >= 2: runs.append({'vis': bool(v_), 'pts': np.round(rdp(p, RDP_TOL), 4).tolist()})
        groups.append({'name': n, 'cat': cat, 'ref': ref, 'runs': runs,
                       'ext': [float(x) for x in (uv[n][..., 0].min(), uv[n][..., 1].min(), uv[n][..., 0].max(), uv[n][..., 1].max())]})
        nv = sum(1 for r in runs if r['vis']); nh = len(runs) - nv
        print(f'{vname:6s} {n:34s} runs vis {nv:3d} hid {nh:3d}  ext u {groups[-1]["ext"][0]:7.2f}..{groups[-1]["ext"][2]:7.2f} v {groups[-1]["ext"][1]:7.2f}..{groups[-1]["ext"][3]:7.2f}')
    out[vname] = {'groups': groups, 'px': [W, H]}
out['meta'] = {'edge': [X0, Y0, X1, Y1], 'bt': BT, 'res': RES}
json.dump(out, open(f'sil_{ONLY}.json' if ONLY else 'sil.json', 'w'))
print('wrote sil.json')
