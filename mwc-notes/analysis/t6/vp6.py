import json, sys, numpy as np, time, calendar
sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/vp')
from an import nodes
A1, A15, A60 = (np.array(json.load(open(p))) for p in ('bn1.json', 'bn_15m.json', 'bn_1h.json'))
def profile(A, t0, t1, rows=120):
    i0, i1 = np.searchsorted(A[:, 0], t0), np.searchsorted(A[:, 0], t1); h, l, v = A[i0:i1, 2], A[i0:i1, 3], A[i0:i1, 5]
    e = np.linspace(l.min(), h.max(), rows + 1); vol = np.zeros(rows)
    for a, b, x in zip(l, h, v):
        ov = np.clip(np.minimum(e[1:], b) - np.maximum(e[:-1], a), 0, None)
        if ov.sum() == 0: ov[min(np.searchsorted(e, a) - 1, rows - 1)] = 1
        vol += ov / ov.sum() * x
    return e, vol
E = (calendar.timegm(time.strptime('2026-12-31 20:55', '%Y-%m-%d %H:%M')) - 7 * 3600) * 1000
keys = {'TP1': 50671.8, 'range low': 50680.44, '21:24 low': 50739.42, 'entry': 50896.72, 'stop': 51077.03, '21:30 high': 51123.71}
out = {}
for tf, m, A in (('1m', 1, A1), ('5m', 5, A1), ('15m', 15, A1), ('1h', 60, A15), ('4h', 240, A60)):
    e, v = profile(A, E - 200 * m * 60000, E); mid = (e[:-1] + e[1:]) / 2
    s, pk = nodes(v); step = e[1] - e[0]; px = lambda r: e[0] + r * step
    nd = [(mid[i], px(a), px(b), s[i] / s.max()) for i, a, b in pk]; poc = mid[v.argmax()]
    desc = []
    for k, p in keys.items():
        if p < e[0] or p > e[-1]: desc.append(f'{k} out'); continue
        ins = [a for a, b, c, d in nd if b <= p <= c]
        desc.append(f"{k} {'in ' + ','.join(f'{x:,.0f}' for x in ins) if ins else 'thin'}")
    print(f"{tf}: POC {poc:,.0f} | nodes " + '; '.join(f'{a:,.0f} ({b:,.0f}-{c:,.0f}) {d:.0%}' for a, b, c, d in sorted(nd, key=lambda x: -x[0])) + '\n    ' + ' | '.join(desc))
    out[tf] = dict(edges=e.tolist(), v=v.tolist(), poc=poc, nodes=nd)
json.dump(out, open('vp6.json', 'w'))
