"""GLB loader: world-space triangles per mesh primitive, KiCad mm frame (x, y down, z up from board bottom)."""
import json, struct, numpy as np
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def _chunks(p):
    d = open(p, 'rb').read(); assert d[:4] == b'glTF'
    off = 12; js = bn = None
    while off < len(d):
        ln, typ = struct.unpack_from('<II', d, off); off += 8
        if typ == 0x4E4F534A: js = json.loads(d[off:off + ln])
        elif typ == 0x004E4942: bn = d[off:off + ln]
        off += ln
    return js, bn
def _acc(js, bn, i):
    a = js['accessors'][i]; bv = js['bufferViews'][a['bufferView']]
    dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
    base = bv.get('byteOffset', 0) + a.get('byteOffset', 0); stride = bv.get('byteStride', 0) or dt.itemsize * n
    if stride == dt.itemsize * n:
        return np.frombuffer(bn, dt, a['count'] * n, base).reshape(a['count'], n)
    raw = np.frombuffer(bn, np.uint8, a['count'] * stride, base).reshape(a['count'], stride)
    return raw[:, :dt.itemsize * n].copy().view(dt).reshape(a['count'], n)
def _mat(n):
    if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
    M = np.eye(4)
    if 'scale' in n: M = np.diag(list(n['scale']) + [1]) @ M
    if 'rotation' in n:
        x, y, z, w = n['rotation']
        R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        T = np.eye(4); T[:3, :3] = R; M = T @ M
    if 'translation' in n:
        T = np.eye(4); T[:3, 3] = n['translation']; M = T @ M
    return M
def load(p):
    """-> list of (path, tris (K,3,3) in KiCad mm: [x, y, z_above_board_bottom])"""
    js, bn = _chunks(p); out = []
    if any(k in js.get('extensionsUsed', []) for k in ('KHR_draco_mesh_compression', 'EXT_meshopt_compression')):
        raise SystemExit(f'{p}: compressed GLB, loader cannot read it')
    def walk(i, P, path):
        n = js['nodes'][i]; M = P @ _mat(n); nm = path + '/' + n.get('name', '?')
        if 'mesh' in n:
            for pr in js['meshes'][n['mesh']]['primitives']:
                if pr.get('mode', 4) != 4: raise SystemExit(f'{p}: primitive mode {pr.get("mode")}')
                v = _acc(js, bn, pr['attributes']['POSITION']).astype(float)
                idx = _acc(js, bn, pr['indices']).reshape(-1, 3) if 'indices' in pr else np.arange(len(v)).reshape(-1, 3)
                w = np.c_[v, np.ones(len(v))] @ M.T
                k = w[:, :3] * 1e3                      # metres -> mm
                kic = np.c_[k[:, 0], k[:, 2], k[:, 1]]  # glTF Y-up -> KiCad (x, y, z); sign of y checked vs Edge.Cuts
                out.append((nm, kic[idx]))
        for ch in n.get('children', []): walk(ch, M, nm)
    for s in js['scenes'][js.get('scene', 0)]['nodes']: walk(s, np.eye(4), '')
    return out
