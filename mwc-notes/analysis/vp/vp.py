import json, numpy as np
import os
A = np.array(json.load(open(os.environ.get('VPDATA', '/tmp/claude-0/s/348816040280/scratchpad/vp/BTC_1m_long.json'))))
T, O, H, L, C, V = A.T
MIN = 60000
def ms(s):  # 'YYYY-MM-DD HH:MM' in UTC+7 -> ms UTC
    import calendar, time
    return (calendar.timegm(time.strptime(s, '%Y-%m-%d %H:%M')) - 7 * 3600) * 1000
def profile(t0, t1, rows=120):
    """Volume profile of 1m candles with open time in [t0, t1): volume spread evenly over each candle's range; up/down by candle colour."""
    i0, i1 = np.searchsorted(T, t0), np.searchsorted(T, t1)
    h, l, v, up = H[i0:i1], L[i0:i1], V[i0:i1], C[i0:i1] >= O[i0:i1]
    lo, hi = l.min(), h.max(); edges = np.linspace(lo, hi, rows + 1); vu = np.zeros(rows); vd = np.zeros(rows)
    for a, b, vol, u in zip(l, h, v, up):
        ra, rb = np.searchsorted(edges, a, 'right') - 1, np.searchsorted(edges, b, 'left') - 1
        ra, rb = max(ra, 0), min(max(rb, ra), rows - 1)
        if b <= a: w = np.zeros(rows); w[ra] = 1
        else:
            ov = np.clip(np.minimum(edges[1:], b) - np.maximum(edges[:-1], a), 0, None); w = ov / ov.sum()
        (vu if u else vd)[:] += w * vol
    return edges, vu, vd
def stats(edges, vu, vd, va=0.70):
    v = vu + vd; mid = (edges[:-1] + edges[1:]) / 2; p = int(v.argmax()); lo = hi = p; tot = v.sum(); acc = v[p]
    while acc < va * tot:
        a = v[lo - 1] if lo > 0 else -1; b = v[hi + 1] if hi < len(v) - 1 else -1
        if b >= a: hi += 1; acc += v[hi]
        else: lo -= 1; acc += v[lo]
    return dict(poc=mid[p], vah=edges[hi + 1], val=edges[lo], mid=mid, v=v)
