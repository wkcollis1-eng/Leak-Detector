import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
out = {'edges': [], 'fps': [], 'thickness': mm(b.GetDesignSettings().GetBoardThickness())}
eb = b.GetBoardEdgesBoundingBox()
out['edge_bbox'] = [mm(eb.GetX()), mm(eb.GetY()), mm(eb.GetRight()), mm(eb.GetBottom())]
for d in b.GetDrawings():
    if d.GetLayerName() == 'Edge.Cuts':
        e = {'shape': d.GetShapeStr(), 'start': [mm(d.GetStart().x), mm(d.GetStart().y)], 'end': [mm(d.GetEnd().x), mm(d.GetEnd().y)], 'w': mm(d.GetWidth())}
        if d.GetShapeStr() == 'Arc':
            e['mid'] = [mm(d.GetArcMid().x), mm(d.GetArcMid().y)]
        out['edges'].append(e)
for fp in b.GetFootprints():
    p = fp.GetPosition()
    f = {'ref': fp.GetReference(), 'value': fp.GetValue(), 'layer': fp.GetLayerName(), 'pos': [mm(p.x), mm(p.y)],
         'rot': fp.GetOrientationDegrees(), 'fpid': fp.GetFPIDAsString(), 'dnp': bool(fp.IsDNP()),
         'models': [(m.m_Filename.split('/')[-1], m.m_Show, [m.m_Offset.x, m.m_Offset.y, m.m_Offset.z], [m.m_Rotation.x, m.m_Rotation.y, m.m_Rotation.z]) for m in fp.Models()],
         'holes': []}
    for pad in fp.Pads():
        if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_NPTH,) or fp.GetReference().startswith('H'):
            q = pad.GetPosition()
            f['holes'].append({'pos': [mm(q.x), mm(q.y)], 'drill': mm(pad.GetDrillSize().x), 'size': mm(pad.GetSize(pcbnew.F_Cu).x) if hasattr(pad, 'GetSize') else None})
    out['fps'].append(f)
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print('edge bbox', out['edge_bbox'], 'thickness', out['thickness'])
for e in out['edges']: print(' ', e)
for f in out['fps']:
    print(f"{f['ref']:5s} {f['value'][:30]:30s} {f['layer']} pos {f['pos'][0]:.2f},{f['pos'][1]:.2f} rot {f['rot']:.0f} dnp {f['dnp']} holes {f['holes']}")
    for m in f['models']: print('      ', m)
