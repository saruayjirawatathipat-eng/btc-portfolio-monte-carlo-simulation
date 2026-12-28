# R-Z: 4h + 1h zones = places where 2+ DIFFERENT kinds of level meet (playbook Part 4).
# Kinds: swing (1h/4h swing highs and lows), range (1h 5-day and 4h 20-day range high/low/midline),
# vrvp (POC, mountains, cliff edges of the 5-day and 20-day volume profile), liquidity (equal 1h highs/lows).
# A zone needs 2+ kinds AND 2+ different prices (so one candle can't confirm itself).
import numpy as np, pandas as pd
M15, H1, H4, DAY = 900_000, 3_600_000, 14_400_000, 86_400_000
ZP = dict(k=3, sw1=120, sw4=120, rng=120, vp_s=480, vp_l=1920, bins=80, mtn=0.5, cliff_hi=0.4, cliff_lo=0.15,
          eq_n=120, eq_tol=0.001, tol=0.2, maxw=0.6, pad=0.1)   # tol/maxw/pad in 1h ATR; lookbacks in candles

def resample(D15, ms, n):
    t = D15['t']; g = (t // ms).astype(np.int64)
    df = pd.DataFrame(dict(g=g, o=D15['o'], h=D15['h'], l=D15['l'], c=D15['c'], v=D15['v']))
    a = df.groupby('g').agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'), v=('v', 'sum'), n=('o', 'size'))
    a = a[a.n == n]
    return dict(t=(a.index.values * ms).astype(float), o=a.o.values, h=a.h.values, l=a.l.values, c=a.c.values, v=a.v.values)

def atr14(h, l, c):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h, pc) - np.minimum(l, pc)
    return pd.Series(tr).ewm(alpha=1/14, adjust=False).mean().values

def pivots(h, l, k):
    H = pd.Series(h).rolling(2*k+1, center=True).max().values; L = pd.Series(l).rolling(2*k+1, center=True).min().values
    return np.where(h == H)[0], np.where(l == L)[0]

def vp_feats(h, l, c, v, tag):
    lo, hi = l.min(), h.max(); n = ZP['bins']
    if hi <= lo: return []
    w = (hi - lo) / n; tp = (h + l + c) / 3
    vol = np.bincount(np.minimum(((tp - lo) / w).astype(int), n - 1), weights=v, minlength=n)
    sm = np.convolve(vol, np.ones(3) / 3, mode='same'); ctr = lo + (np.arange(n) + 0.5) * w
    out = [(float(ctr[vol.argmax()]), 'vrvp', tag + ' POC')]
    for i in range(1, n - 1):
        if sm[i] >= sm[i-1] and sm[i] > sm[i+1] and sm[i] >= ZP['mtn'] * sm.max(): out.append((float(ctr[i]), 'vrvp', tag + ' mountain'))
    mx = vol.max()
    for i in range(n - 2):
        if vol[i] >= ZP['cliff_hi'] * mx and max(vol[i+1], vol[i+2]) <= ZP['cliff_lo'] * mx: out.append((float(lo + (i + 1) * w), 'vrvp', tag + ' cliff edge'))
        if vol[i+2] >= ZP['cliff_hi'] * mx and max(vol[i], vol[i+1]) <= ZP['cliff_lo'] * mx: out.append((float(lo + (i + 2) * w), 'vrvp', tag + ' cliff edge'))
    return out

def cluster(f, atr):
    f = sorted(f); out = []; cur = []
    tol, mw, pad = ZP['tol'] * atr, ZP['maxw'] * atr, ZP['pad'] * atr
    for x in f:
        if cur and (x[0] - cur[-1][0] > tol or x[0] - cur[0][0] > mw): out.append(cur); cur = []
        cur.append(x)
    if cur: out.append(cur)
    Z = []
    for cl in out:
        kinds = sorted(set(q[1] for q in cl)); prices = set(round(q[0], 8) for q in cl)
        if len(kinds) >= 2 and len(prices) >= 2:
            Z.append((cl[0][0] - pad, cl[-1][0] + pad, tuple(kinds), tuple(sorted(set(q[2] for q in cl)))))
    return Z

def build(D15, start):
    D1 = resample(D15, H1, 4); D4 = resample(D15, H4, 16); k = ZP['k']
    a1 = atr14(D1['h'], D1['l'], D1['c']); ph1, pl1 = pivots(D1['h'], D1['l'], k); ph4, pl4 = pivots(D4['h'], D4['l'], k)
    t4c = D4['t'] + H4; t15c = D15['t'] + M15; Z = {}
    for g in range(max(int(np.searchsorted(D1['t'], start - 2 * DAY)), ZP['sw1']), len(D1['t'])):
        T = D1['t'][g] + H1; q = int(np.searchsorted(t4c, T, 'right')) - 1; e = int(np.searchsorted(t15c, T, 'right')) - 1
        if q < ZP['rng'] - 1 or e < ZP['vp_l'] - 1: continue
        f = []
        for idx, arr, nm in ((ph1, D1['h'], '1h swing high'), (pl1, D1['l'], '1h swing low')):
            f += [(float(arr[p]), 'swing', nm) for p in idx[(idx + k <= g) & (idx >= g - ZP['sw1'])]]
        for idx, arr, nm in ((ph4, D4['h'], '4h swing high'), (pl4, D4['l'], '4h swing low')):
            f += [(float(arr[p]), 'swing', nm) for p in idx[(idx + k <= q) & (idx >= q - ZP['sw4'])]]
        for X, ee, nm in ((D1, g, '1h'), (D4, q, '4h')):
            hi = float(X['h'][ee - ZP['rng'] + 1:ee + 1].max()); lo = float(X['l'][ee - ZP['rng'] + 1:ee + 1].min())
            f += [(hi, 'range', nm + ' range high'), (lo, 'range', nm + ' range low'), ((hi + lo) / 2, 'range', nm + ' range mid')]
        for n, tag in ((ZP['vp_s'], '5d VRVP'), (ZP['vp_l'], '20d VRVP')):
            s = slice(e - n + 1, e + 1); f += vp_feats(D15['h'][s], D15['l'][s], D15['c'][s], D15['v'][s], tag)
        for idx, arr, nm, agg in ((ph1, D1['h'], 'equal highs', max), (pl1, D1['l'], 'equal lows', min)):
            ps = idx[(idx + k <= g) & (idx >= g - ZP['eq_n'])]
            for i in range(len(ps)):
                for jj in range(i + 1, len(ps)):
                    a_, b_ = float(arr[ps[i]]), float(arr[ps[jj]])
                    if abs(a_ - b_) <= ZP['eq_tol'] * a_: f.append((agg(a_, b_), 'liquidity', nm))
        Z[g] = cluster(f, a1[g])
    return D1, Z

def zone_at(C, dt, price):
    g = int(np.searchsorted(C['zt1c'], dt, 'right')) - 1
    for z in C['zones'].get(g, []):
        if z[0] <= price <= z[1]: return z
    return None
