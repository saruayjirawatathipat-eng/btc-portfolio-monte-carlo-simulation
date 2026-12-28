import sys, json, numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks, peak_widths
sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/vp'); import vp
TFM = {'1m': 1, '5m': 5, '15m': 15, '1h': 60, '4h': 240}
N, ROWS = 200, 120
def nodes(v):
    s = gaussian_filter1d(v, 1.5, mode='nearest'); mx = s.max(); z = np.r_[0, s, 0]
    pk, _ = find_peaks(z, prominence=0.15 * mx); w = peak_widths(z, pk, rel_height=0.5)
    return s, [(int(p) - 1, w[2][k] - 0.5, w[3][k] - 0.5) for k, p in enumerate(pk)]
def run(name, entry_s, keys, src=vp, quiet=False):
    E = src.ms(entry_s); out = {}
    for tf, m in TFM.items():
        e, vu, vd = src.profile(E - N * m * 60000, E, ROWS); st = src.stats(e, vu, vd); mid = st['mid']; v = st['v']
        s, pk = nodes(v); step = e[1] - e[0]; px = lambda r: e[0] + r * step
        nd = [(mid[i], px(a), px(b), s[i] / s.max()) for i, a, b in pk]
        out[tf] = dict(edges=e.tolist(), v=v.tolist(), vu=vu.tolist(), s=s.tolist(), poc=st['poc'], vah=st['vah'], val=st['val'], nodes=nd)
        if quiet: continue
        print(f"\n{name} {tf}: range {e[0]:,.0f}-{e[-1]:,.0f} (row {step:.1f}) POC {st['poc']:,.0f} VA {st['val']:,.0f}-{st['vah']:,.0f}")
        print('  nodes peak (edges) size:', '; '.join(f"{a:,.0f} ({b:,.0f}-{c:,.0f}) {d:.0%}" for a, b, c, d in sorted(nd, key=lambda x: -x[0])))
        for k, p in keys.items():
            if p < e[0] or p > e[-1]: print(f'  {k} {p:,.0f}: outside the range'); continue
            r = int(np.clip((p - e[0]) // step, 0, ROWS - 1)); ins = [f'{a:,.0f}' for a, b, c, d in nd if b <= p <= c]
            ed = min((abs(p - x), x, 'bottom edge' if j == 0 else 'top edge', a) for a, b, c, d in nd for j, x in enumerate((b, c)))
            print(f"  {k} {p:,.0f}: vol {s[r] / s.max():.0%}; {'in node ' + ','.join(ins) if ins else 'thin area'}; nearest edge {ed[1]:,.0f} = {ed[2]} of node {ed[3]:,.0f} ({(p - ed[1]) / p * 100:+.2f}%)")
    return out
if __name__ == '__main__':
    R = run('T1', '2026-12-25 22:30', {'stop': 49087.9, 'sweep wick': 49126, 'level': 49205, 'entry': 49270, 'TP1': 49400, 'TP2': 49650, 'TP3': 49770})
    json.dump(R, open('/tmp/claude-0/s/348816040280/scratchpad/vp/T1.json', 'w'))
