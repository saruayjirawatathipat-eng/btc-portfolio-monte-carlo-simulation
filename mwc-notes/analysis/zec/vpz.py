import json, sys, numpy as np, time
sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/vp')
from an import nodes
def load(p):
    A = np.array(json.load(open(p))); return A
A1, A15 = load('ZEC_1m.json'), load('ZEC_15m_long.json')
def profile(A, t0, t1, rows=120):
    i0, i1 = np.searchsorted(A[:, 0], t0), np.searchsorted(A[:, 0], t1); h, l, v = A[i0:i1, 2], A[i0:i1, 3], A[i0:i1, 5]
    e = np.linspace(l.min(), h.max(), rows + 1); vol = np.zeros(rows)
    for a, b, x in zip(l, h, v):
        ov = np.clip(np.minimum(e[1:], b) - np.maximum(e[:-1], a), 0, None)
        if ov.sum() == 0: ov[min(np.searchsorted(e, a) - 1, rows - 1)] = 1
        vol += ov / ov.sum() * x
    return e, vol
u = lambda s: int(time.mktime(time.strptime('2026-12-29 ' + s, '%Y-%m-%d %H:%M'))) * 1000
TF = {'1m': 1, '5m': 5, '15m': 15, '1h': 60, '4h': 240}; out = {}
for name, E, keys in (('T4', u('12:30'), {'stop': 811.95, 'entry': 817.29, 'TP1': 826.26, 'TP': 832.28}),
                      ('T5', u('13:10'), {'TP (50 EMA)': 817.45, 'entry': 820.77, 'stop': 823.68, '19:50 high': 823.87})):
    out[name] = {}
    for tf, m in TF.items():
        A = A1 if m <= 15 else A15; e, v = profile(A, E - 200 * m * 60000, E); mid = (e[:-1] + e[1:]) / 2
        s, pk = nodes(v); step = e[1] - e[0]; px = lambda r: e[0] + r * step
        nd = [(mid[i], px(a), px(b), s[i] / s.max()) for i, a, b in pk]; poc = mid[v.argmax()]
        desc = []
        for k, p in keys.items():
            if p < e[0] or p > e[-1]: desc.append(f'{k} out of range'); continue
            ins = [a for a, b, c, d in nd if b <= p <= c]
            ed = min((abs(p - x), x, 'bottom' if j == 0 else 'top') for a, b, c, d in nd for j, x in enumerate((b, c)))
            desc.append(f"{k} {p}: {'in node ' + ','.join(f'{x:.1f}' for x in ins) if ins else 'thin'} (nearest edge {ed[1]:.2f} {ed[2]})")
        print(f"{name} {tf}: POC {poc:.2f} | nodes " + '; '.join(f'{a:.1f} ({b:.1f}-{c:.1f}) {d:.0%}' for a, b, c, d in sorted(nd, key=lambda x: -x[0])) + '\n    ' + ' | '.join(desc))
        out[name][tf] = dict(edges=e.tolist(), v=v.tolist(), poc=poc, nodes=nd)
json.dump(out, open('vp_zec.json', 'w'))
