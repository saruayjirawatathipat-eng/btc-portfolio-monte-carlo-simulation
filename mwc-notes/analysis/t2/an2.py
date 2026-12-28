import sys, json, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full/v5'); sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/wfix')
import mwc_full_bt as V1, zones as Zm, w6, w7
def load(tf):
    d = json.load(open(f'/tmp/claude-0/s/348816040280/scratchpad/t2/BTC_{tf}.json'))
    a = np.array([[float(x) for x in r[:6]] for r in d]); return {k: a[:, i] for i, k in enumerate('tohlcv')}
TH = lambda ms: (pd.to_datetime(ms, unit='ms') + pd.Timedelta(hours=7)).strftime('%H:%M')
U = lambda s: pd.Timestamp(s).value // 10**6
ENTRY = U('2026-12-27 15:14')
# --- wedge finder (same logic as the fixed Pine) on 1m
D = load('1m'); o, h, l, c, t = D['o'], D['h'], D['l'], D['c'], D['t']
P = dict(w6.P0); P['maxSeg'] = 0.6; P['p1'] = 'entered'
out, found = w7.run2(o, h, l, c, P)
print('wedges found on 1m in the last day:', len(found))
for w in found:
    if t[w['found']] < U('2026-12-27 13:30'): continue
    print(f"  {'falling' if w['fam'] == 1 else 'rising'} shown {TH(t[w['found']] + 60000)} end {TH(t[w['end']] + 60000)} {'BREAK' if 'sig' in w else 'removed'} | " + ', '.join(f'{TH(t[q[0]])} {q[1]:.1f} (line {q[2]})' for q in w['tests']))
# my own check of the user's wedge: swing highs/lows 21:40-22:13 (2 bars each side)
a, b = int(np.searchsorted(t, U('2026-12-27 14:39'))), int(np.searchsorted(t, U('2026-12-27 15:14')))
ph, pl = V1.pivots(h, l, 2)
print('1m swing highs:', [(TH(t[i]), h[i]) for i in ph if a <= i < b]); print('1m swing lows :', [(TH(t[i]), l[i]) for i in pl if a <= i < b])
# RSI line (falling line over the last two falling RSI pivot highs) at 22:13
r = V1.rsi(c); X = dict(r=r); rh, rl = V1.pivots(r, r, 2); X['rph'], X['rpl'] = rh, rl
for k in range(b - 6, b + 2):
    ln = V1.rsi_line(X, k, 1); brk = V1.rsi_break(X, k, 1)
    print(f"  RSI {TH(t[k])} {r[k]:.1f} | line {('from %s %.1f slope %.2f -> %.1f' % (TH(t[ln[0]]), ln[1], ln[2], ln[1] + ln[2] * (k - ln[0]))) if ln else '-'} | break {brk}")
# VRVP POC of the chart's visible range (12:30-15:13 UTC), $10 rows
a2 = int(np.searchsorted(t, U('2026-12-27 12:30'))); s = slice(a2, b); tp = (h[s] + l[s] + c[s]) / 3
edges = np.arange(np.floor(l[s].min() / 10) * 10, h[s].max() + 10, 10); vol = np.histogram(tp, edges, weights=D['v'][s])[0]
top = np.argsort(vol)[::-1][:6]; print('visible-range VRVP: POC', edges[vol.argmax()], '-', edges[vol.argmax()] + 10, '| biggest rows', sorted([(int(edges[i]), round(vol[i])) for i in top]))
# 4h/1h zones (my rule) at the entry
D15 = load('15m'); D1z, Z = Zm.build(D15, U('2026-12-26 00:00')); C = dict(zt1c=D1z['t'] + 3600000, zones=Z)
for px in (49761.2, 49790, 49826, 49978):
    print('zone at', px, Zm.zone_at(C, ENTRY, px))
g = int(np.searchsorted(C['zt1c'], ENTRY, 'right')) - 1
print('zones near price:', [(round(z[0]), round(z[1]), z[3]) for z in Z[g] if 49500 < z[1] and z[0] < 50300])
