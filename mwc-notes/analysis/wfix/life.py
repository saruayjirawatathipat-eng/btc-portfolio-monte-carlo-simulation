# How long a broken wedge would stay on the chart under "When its TP or SL is hit" (same SL/TP formulas as the Pine)
import pickle, numpy as np, pandas as pd
R = pickle.load(open('broad.pkl', 'rb'))
m = np.load('/home/user/btc-backtest/data/btc_1m.npz')
df = pd.DataFrame({k: m[k] for k in 'ohlc'}, index=pd.to_datetime(m['t'], unit='ms'))
TF = {'1h': ('1h', 730), '15m': ('15min', 120), '5m': ('5min', 40)}
for tf, (rule, days) in TF.items():
    key = [k for k in R if k[0] == tf and 'entered' in k[1]][0]
    x = df[df.index >= df.index[-1] - pd.Timedelta(days=days)].resample(rule).agg({'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}).dropna()
    h, l, c = x.h.values, x.l.values, x.c.values; life = []; how = {'TP': 0, 'SL': 0, 'neither': 0}
    for w in R[key][1]:
        if not w['sig']: continue
        b, fam, u = w['end'], w['fam'], w['u']
        A = lambda i: w['y1'] + w['sA'] * (i - w['x1']); B = lambda i: w['y2'] + w['sB'] * (i - w['x2'])
        bk = 1 if (fam == 1) == (u == 1) else 2; op = 3 - bk
        fromX = [q[0] for q in w['tests'] if q[2] == op][-1]
        Op = A(b) if op == 1 else B(b)
        ex = h[fromX:b + 1].max() if fam == -1 else l[fromX:b + 1].min()
        sl = max(ex, Op) if fam == -1 else min(ex, Op)
        tp = w['tests'][4][1] + fam * abs(w['y1'] - B(w['x1']))
        n = None
        for j in range(b + 1, min(len(c), b + 1001)):
            hitTp = l[j] <= tp if fam == -1 else h[j] >= tp; hitSl = h[j] >= sl if fam == -1 else l[j] <= sl
            if hitTp or hitSl: n = j - b; how['SL' if hitSl else 'TP'] += 1; break
        if n is None: how['neither'] += 1; n = 9999
        life.append(n)
    a = np.array(life)
    print(f"{tf:4s} {key[1]}: {len(a)} broken wedges | candles until TP or SL: median {np.median(a):.0f}, 75th pct {np.percentile(a, 75):.0f}, 90th {np.percentile(a, 90):.0f} | still on chart at 50 candles: {np.mean(a > 50) * 100:.0f}% | {how}")
